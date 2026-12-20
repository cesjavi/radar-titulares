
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
eso toma la docker image creada mi-app-radar:1.0 y ejecuta un docker container con esa docker image y el id es un id extraño como f5f70e896dc8, el nombre aparece a lo ultimo en la columna NAMES, se configura en el campo container_name en docker-compose.yml

la imagen hay que ir actualizandole su nombre en docker-compose.yml, se puede automatizar mas eso, pero esta mas bueno ser consciente de lo que se está haciendo

si ingresas a http://ip-privada:10000 (en mi caso 192.168.0.56) ya funciona porque está el container ejecutandose
---

para visualizar los containers funcionando:

```
docker ps
```

ahí se ve que imagen esta funcionando y cual mapeo de puertos tiene (contenedor docker a localhost del servidor 8000 a 10000)

---

para ingresar con el usuario admin debes crear una contraseña

primero debes tener el nombre id del contenedor (ej: f5f70e896dc8) (y terminal interactiva -it y la shell ssh)

```
docker exec -it f5f70e896dc8 sh
```

una vez dentro de la terminal sh, debes elegir una contraseña para admin de 12 caracteres:

```
python -m radar create-admin admin
```

---

como recolectar datos


primero debemos entrar a la terminal del contenedor docker:

```
docker radarapp exec -it sh
```

una vez dentro, recolectamos datos:

```
python -m radar demo-load
```
