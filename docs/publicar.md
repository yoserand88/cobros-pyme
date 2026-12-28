# Publicar el sistema

## A. Mostrar la demo desde tu PC (gratis, temporal)

Requisitos: la base se llama `yupay`, contiene solo datos ficticios y **todos** sus usuarios tienen claves largas. Si la creaste con los datos de demostración de Odoo, archiva los usuarios `demo` y `portal`.

```
docker compose -f docker-compose.yml -f docker-compose.tunel.yml up -d
docker compose -f docker-compose.yml -f docker-compose.tunel.yml logs tunel
```

Busca la dirección que termina en `trycloudflare.com` y ábrela en el celular. Cambia cada vez que reinicias el túnel y deja de funcionar si apagas la PC. Al terminar:

```
docker compose -f docker-compose.yml -f docker-compose.tunel.yml down
```

## B. Servidor en internet

Necesitas Ubuntu 24.04 con 2 procesadores y 4 GB de memoria, Docker con Compose, y los puertos 80 y 443 abiertos.

1. Apunta tu dominio, y sus subdominios, a la IP del servidor. Compruébalo: `nslookup prueba.TU_DOMINIO` debe devolver esa IP.
2. En el servidor:

```
git clone https://github.com/yoserand88/cobros-pyme.git
cd cobros-pyme
sudo bash servidor/instalar.sh TU_DOMINIO
sudo bash servidor/nuevo-cliente.sh donarosa correo@cliente.com "Bodega Doña Rosa"
```

En Oracle Cloud abre los puertos en dos lugares: la Security List de la red y el propio Ubuntu:

```
sudo iptables -I INPUT 5 -p tcp -m multiport --dports 80,443 -j ACCEPT
sudo netfilter-persistent save
```

### Respaldos

`sudo crontab -e` y agrega, con la ruta real del proyecto:

```
0 3 * * * bash /home/ubuntu/cobros-pyme/servidor/respaldar.sh >> /var/log/cobros-respaldo.log 2>&1
```

Se guardan en `respaldos/`, dentro del mismo servidor. **Copia esa carpeta a otro lugar con frecuencia**: si pierdes el servidor, también los pierdes. Prueba restaurar antes de recibir datos reales:

```
sudo bash servidor/restaurar.sh respaldos/donarosa-FECHA donarosa2
```
