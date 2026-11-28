# escucha/

Dos páginas para oír con método. Las dos funcionan sin internet y sin instalar nada, pero necesitan que primero se genere el audio con su preparador (el audio no está en el repo).

| Carpeta | Qué es |
| :--- | :--- |
| [`prueba-de-oido/`](prueba-de-oido/LEEME.md) | Prueba a ciegas (ABX) con «sobres sellados»: 16 intentos, pasa con 12 o más, y no se ven los aciertos hasta el final. Uno de los sobres guarda una copia exacta, como control. |
| [`sala-de-escucha/`](sala-de-escucha/LEEME.md) | Todas las versiones del mismo tramo, con nombre y sincronizadas: original, FLOW puro, MP3, Opus, AAC y Vorbis a varias calidades, las reconstrucciones exactas, las tres formas de subir el volumen y tres versiones de sonido espacial. |

Las medidas que usan los preparadores:

```mermaid
flowchart LR
    A["Canción"] --> B["Recortar un tramo"]
    B --> C["Codificar con cada códec"]
    C --> D["Alinear muestra por muestra"]
    D --> E["Igualar el volumen<br/>a menos de 0,05 LU"]
    E --> F["Medir: peso, agudos<br/>que se pierden, exactitud"]
    F --> G["Página para escuchar"]
```

Avisos: nadie ha escuchado estas páginas todavía (se probaron en silencio), y los preparadores traen al inicio las rutas del equipo donde se hicieron; hay que ajustarlas.
