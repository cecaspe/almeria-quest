# Almería Quest

Un mapa de papel de la provincia de Almería con los mejores sitios para comer, playas, pueblos, setas, pesca, rutas y cielos estrellados. Cada amigo se hace un selfie, se convierte en un personaje recortado y presenta los spots que añade.

Es una web estática: no hay que compilar nada. Todo lo que se publica está en `app/`.

## Ponerlo en marcha con los amigos

### 1. Publicar la web

En GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**. Después, **Actions → Publicar el mapa → Run workflow**. La dirección sale en esa misma página al terminar.

GitHub Pages es gratis en repositorios públicos; en uno privado hace falta un plan de pago. Si prefieres que el repositorio sea privado sin pagar, conéctalo a Netlify o Cloudflare Pages e indica `app` como carpeta que publicar (sin comando de compilación). En ese caso, la previsión del tiempo no se actualiza sola.

La web publicada la puede abrir cualquiera que tenga la dirección, aunque el repositorio sea privado.

### 2. Crear la base de datos compartida

Sin este paso la app funciona, pero cada uno ve solo los spots de su propio móvil.

1. Crea un proyecto gratuito en [supabase.com](https://supabase.com).
2. Abre `supabase/instalar.sql`, cambia `CAMBIA-ESTA-CLAVE` por la clave de vuestro grupo (5 caracteres o más; cuanto más larga, más difícil de adivinar) y pégalo entero en **SQL Editor → Run**. No subas a GitHub el fichero con la clave puesta.
3. En los ajustes de la API del proyecto, copia la **URL** (`https://….supabase.co`) y la clave **publishable** (o `anon`).
4. Pégalas en `app/config.js` y sube el cambio. Esa clave puede ser pública. La `secret` o `service_role`, nunca.

### 3. Invitar

Entra en la web con la clave del grupo y crea tu personaje. En **Mi personaje → Invitar a un amigo** tienes un enlace que ya lleva la clave dentro.

## Selfies y privacidad

- El recorte se hace en el móvil de cada uno, con un modelo incluido en `app/selfie/`. La foto original no se guarda ni se envía.
- A la base de datos solo llega el personaje recortado, y solo lo ve quien tiene la clave del grupo.
- Cada personaje tiene un secreto guardado en su navegador: solo su dueño puede cambiarlo, borrarlo o borrar sus spots. **Usarlo en otro móvil** da un enlace personal para no perderlo, porque algunos navegadores borran los datos de webs que no se visitan.
- **Borrar mi personaje** elimina la imagen y todos sus spots.
- Quien no quiera poner su cara puede salir como muñeco de papel.
- Si la clave se escapa, vuelve a ejecutar `instalar.sql` con otra: no se pierde nada. Para quitar un spot ajeno, bórralo en Supabase, en la tabla `aq_spots`.

## Probarlo en el ordenador

```bash
cd app && python3 -m http.server 8000
```

Y abre `http://localhost:8000`.

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| `app/` | La web: mapa, datos, fotos y personajes |
| `app/config.js` | Conexión con la base de datos del grupo |
| `app/nube.js` | Lectura y escritura de spots compartidos |
| `app/selfie/` | Recorte del selfie |
| `supabase/` | Instalación de la base de datos |
| `tools/` | Scripts que generan los datos. `actualizar.sh` renueva la previsión; los demás necesitan descargas de OpenStreetMap que no están en el repositorio |
| `.github/workflows/` | Publicación automática y tiempo diario |

## La previsión del tiempo

**Publicar el mapa** se ejecuta cada madrugada: descarga viento, lluvia, oleaje y datos de setas, y vuelve a publicar la web. Si un día fallan las descargas, se queda la previsión anterior; si pasa de 36 horas, la tarea sale en rojo y GitHub avisa por correo. Cada 40 días sin cambios guarda la previsión en el repositorio, para que GitHub no apague la tarea por inactividad. Se puede lanzar a mano en **Actions → Publicar el mapa → Run workflow**.

Créditos y licencias en [LICENCIAS.md](LICENCIAS.md).
