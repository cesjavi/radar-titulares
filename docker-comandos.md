
parados donde esta el Dockerfile

```
 docker build -t mi-app-radar:1.0 .
```

así creamos una imagen de docker y vemos que fue creada con:

```
docker images
```
parados en cualquier lado, solo hay que tener docker instalado

---

y para el docker-compose.yml ejecutar en el mismo lugar donde esta:

```
docker compose up -d
```
eso toma la docker image creada mi-app-radar:1.0 y ejecuta un docker container con esa docker image y el nombre del container esta configurado dentro de docker-compose.yml

la imagen hay que ir actualizandole el nombre en docker-compose.yml, se puede automatizar mas eso, pero esta mas bueno ser consciente de lo que se está haciendo

si ingresas a http://ip-privada:10000 (en mi caso 192.168.0.56) ya funciona porque está el container ejecutandose
---

para visualizar los containers funcionando:

```
docker ps
```

ahí se ve que imagen esta funcionando y cual mapeo de puertos tiene (contenedor docker a localhost del servidor 8000 a 10000)
