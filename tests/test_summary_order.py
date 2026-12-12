"""Pruebas para el ordenamiento y filtros de grupos en la página principal."""

from __future__ import annotations

from datetime import timedelta

from radar.models import Media, StoryGroup
from radar.timeutil import utcnow
from tests.conftest import login


def test_summary_groups_ordering_and_filters(client, admin, db):
    m1 = Media(slug="m1", name="Medio 1", base_url="https://m1.com", allowed_domains="m1.com")
    m2 = Media(slug="m2", name="Medio 2", base_url="https://m2.com", allowed_domains="m2.com")
    db.add_all([m1, m2])
    db.flush()

    # Mediodía de Buenos Aires (15:00 UTC) para que g3 y g4 compartan siempre el mismo día local.
    now = utcnow().replace(hour=15, minute=0, second=0, microsecond=0)
    # Grupo 1: Antiguo (hace 5 días), 5 medios independientes, 5 notas
    g1 = StoryGroup(
        title="Grupo Alfa Antiguo",
        first_seen_at=now - timedelta(days=5),
        article_count=5,
        independent_media_count=5,
        status="open",
    )
    # Grupo 2: Reciente (hace 1h), 1 solo medio, 10 notas
    g2 = StoryGroup(
        title="Grupo Beta Un Medio",
        first_seen_at=now - timedelta(hours=1),
        article_count=10,
        independent_media_count=1,
        status="open",
    )
    # Grupo 3: Reciente (hace 30 min), 2 medios independientes, 2 notas
    g3 = StoryGroup(
        title="Grupo Gamma Hoy Dos Medios",
        first_seen_at=now - timedelta(minutes=30),
        article_count=2,
        independent_media_count=2,
        status="open",
    )
    # Grupo 4: Reciente (mismo día, 2h antes que g3), 3 medios independientes, 4 notas
    g4 = StoryGroup(
        title="Grupo Delta Hoy Mas Clonado",
        first_seen_at=now - timedelta(hours=2),
        article_count=4,
        independent_media_count=3,
        status="open",
    )
    db.add_all([g1, g2, g3, g4])
    db.commit()

    login(client)

    # 1. Por defecto (orden="recientes_medios"): día más reciente primero, dentro del día más
    #    clonado (g4 con 3 medios antes que g3 con 2), antes que g1 (hace 5 días aunque tenga 5
    #    medios), y los de 2+ medios antes que g2 (1 solo medio).
    res = client.get("/")
    assert res.status_code == 200
    idx_g1 = res.text.find("Grupo Alfa Antiguo")
    idx_g2 = res.text.find("Grupo Beta Un Medio")
    idx_g3 = res.text.find("Grupo Gamma Hoy Dos Medios")
    idx_g4 = res.text.find("Grupo Delta Hoy Mas Clonado")
    assert -1 not in (idx_g1, idx_g2, idx_g3, idx_g4)
    assert idx_g4 < idx_g3 < idx_g1 < idx_g2

    # 2. Orden "medios" (histórico): g1 (5 medios) aparece primero
    res_medios = client.get("/?orden=medios")
    assert res_medios.status_code == 200
    assert res_medios.text.find("Grupo Alfa Antiguo") < res_medios.text.find("Grupo Delta Hoy Mas Clonado")

    # 3. Orden "recientes": g3 (hace 30 min) aparece antes que g2 (1h) y g1 (5 días)
    res_recientes = client.get("/?orden=recientes")
    assert res_recientes.status_code == 200
    assert (res_recientes.text.find("Grupo Gamma Hoy Dos Medios")
            < res_recientes.text.find("Grupo Beta Un Medio")
            < res_recientes.text.find("Grupo Alfa Antiguo"))

    # 4. Orden "notas": g2 (10 notas) debe aparecer antes que g1 (5 notas)
    res_notas = client.get("/?orden=notas")
    assert res_notas.status_code == 200
    assert res_notas.text.find("Grupo Beta Un Medio") < res_notas.text.find("Grupo Alfa Antiguo")

    # 5. Filtro min_medios=2: g2 (1 medio) queda excluido
    res_filter = client.get("/?min_medios=2")
    assert res_filter.status_code == 200
    assert "Grupo Delta Hoy Mas Clonado" in res_filter.text
    assert "Grupo Beta Un Medio" not in res_filter.text
