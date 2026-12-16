"""Evita regresiones de transferencia en el cron y la portada."""
from contextlib import contextmanager
from datetime import timedelta

import pytest
from sqlalchemy import event, select

from radar.analysis.engine import load_docs
from radar.db import get_engine
from radar.models import AppSetting, PostArticleLink, StoryGroup, StoryGroupMember
from radar.social.match import link_posts
from radar.timeutil import utcnow
from tests.conftest import login
from tests.test_analysis import add, media  # noqa: F401
from tests.test_social import add_account, add_post


@contextmanager
def outgoing_selects():
    statements = []

    def capture(_conn, _cursor, statement, parameters, _context, _executemany):
        if statement.lstrip().lower().startswith("select"):
            statements.append((" ".join(statement.lower().split()), parameters))

    engine = get_engine()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", capture)


def test_analysis_does_not_read_body_and_social_skips_articles_without_posts(db, media):
    recent = [
        add(db, media["perfil"], "Apertura del museo Puerto Azul", body_text="Texto sintético " * 500),
        add(db, media["infobae"], "Obras en el museo Puerto Azul", body_text="Otro texto " * 500),
    ]
    old = add(db, media["perfil"], "Historia del museo Puerto Azul", minutes=8 * 24 * 60)
    old.search_text = "historia del museo puerto azul"
    db.commit()
    db.expunge_all()

    with outgoing_selects() as queries:
        docs = {doc.id: doc for doc in load_docs(db)}
    assert all(docs[a.id].recent for a in recent)
    assert not docs[old.id].recent
    article_selects = [sql for sql, _ in queries if " from articles " in sql]
    assert article_selects and all("body_text" not in sql for sql in article_selects)

    with outgoing_selects() as queries:
        assert link_posts(db).posts == 0
    assert not any(" from articles " in sql for sql, _ in queries)


def test_social_loads_only_needed_fields_even_for_old_explicit_links(db, media):
    add(db, media["perfil"], "Actividad del museo", body_text="Texto sintético " * 500)
    old = add(db, media["infobae"], "Historia de la estación", minutes=8 * 24 * 60,
              body_text="Otro texto " * 500)
    post = add_post(db, add_account(db), 1, "Archivo de la estación", links=[old.canonical_url])
    key = post.id, old.id
    db.commit()
    db.expunge_all()

    with outgoing_selects() as queries:
        summary = link_posts(db)
    assert summary.articles == 1 and summary.explicit == 1
    link = db.scalar(select(PostArticleLink).where(
        PostArticleLink.post_id == key[0], PostArticleLink.article_id == key[1]))
    assert link.link_type == "enlace" and link.time_delta_seconds > 0
    article_selects = [sql for sql, _ in queries if " from articles " in sql]
    assert len(article_selects) == 3 and all("body_text" not in sql for sql in article_selects)


@pytest.mark.parametrize("excluded", [False, True])
def test_summary_only_loads_card_details_for_displayed_groups(client, admin, db, media, excluded):
    ids = []
    now = utcnow()
    for i in range(9):
        group = StoryGroup(
            title=f"Grupo de prueba {i}", status="open", article_count=1,
            independent_media_count=2, first_seen_at=now - timedelta(minutes=i),
        )
        article = add(db, media["perfil"], f"Titular {'Excluir' if i == 0 else 'Visible'} {i}",
                      body_text="Texto sintético " * 500)
        db.add(group)
        db.flush()
        db.add(StoryGroupMember(group_id=group.id, article_id=article.id, status="activo"))
        ids.append(article.id)
    if excluded:
        db.add(AppSetting(key="summary_excluded_terms", value="excluir"))
    db.commit()

    login(client)
    with outgoing_selects() as queries:
        response = client.get("/")
    assert response.status_code == 200
    assert ("Grupo de prueba 0" in response.text) is not excluded
    assert ("Grupo de prueba 6" in response.text) is excluded
    assert "Grupo de prueba 7" not in response.text

    # Las consultas por IDs son las del selectinload; la de últimas noticias es independiente.
    card_queries = [(sql, params) for sql, params in queries
                    if " from articles where articles.id in (" in sql]
    assert all("body_text" not in sql for sql, _ in card_queries)
    detail_queries = [params for sql, params in card_queries if "published_precision" in sql]
    assert len(detail_queries) == 1
    params = detail_queries[0]
    assert set(params.values() if isinstance(params, dict) else params) == set(
        ids[1:7] if excluded else ids[:6])
    assert len(card_queries) == (2 if excluded else 1)
