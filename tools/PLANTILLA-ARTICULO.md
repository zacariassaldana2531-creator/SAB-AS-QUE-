# Plantilla de contenido (Lumbrario)

Cada pieza se escribe en un archivo `.txt` dentro de `tools/nuevo/<lote>/` y se incorpora con:

```
TODAY=AAAA-MM-DD node tools/merge-nuevo.js tools/nuevo/<lote>
node tools/build-pages.js
```

Entra siempre como **contrastado con las fuentes**. Pasa a **verificado** solo después de una segunda revisión de datos, que se anota en el historial desde el panel editorial.

## Campos

| Campo | Obligatorio | Uso |
|---|---|---|
| `@id` | sí | Identificador único: `a-` artículo, `c-` curiosidad, `m-` mito |
| `cat:` | sí | Id de categoría existente (no se crean categorías desde aquí) |
| `type:` | sí | `articulo`, `curiosidad` o `mito` |
| `verdict:` | en mitos | `falso` o `matizado` |
| `sub:` | sí | Subtema |
| `level:` | sí | `1` básico · `2` intermedio · `3` avanzado |
| `claim:` | sí | `hecho`, `teoria`, `creencia`, `leyenda`… (tipo de afirmación) |
| `title:` / `desc:` | sí | Título y resumen |
| `img:` + `alt:` | opcional | Imagen de Wikimedia Commons; `alt:` es obligatorio si hay imagen |
| `src: URL \| institución o autor \| título` | sí (≥1) | Una línea por fuente real y comprobable |
| `q: pregunta \| o1 ; o2 ; o3 ; o4 \| índice correcto \| explicación` | recomendado | Pregunta del quiz |
| `concept: término \| definición \| id-opcional` | opcional | Conceptos clave; el id enlaza a otra pieza |
| `rel: id` | opcional | Contenido relacionado fijo (debe existir) |

### Curiosidades y mitos
`b:` párrafos del texto (uno por línea) y `d:` bloque «A fondo». Mínimo 185 palabras.

### Artículos
`intro:`, luego secciones: `h:` título, `p:` párrafos y `ex:` un ejemplo concreto de esa sección; `f:` datos complementarios; `conclusion:`. Mínimo 300 palabras.

## Reglas
- No inventar datos, fuentes, autores, enlaces ni citas. Lo que no se pueda comprobar se quita o se matiza.
- Cada cifra, fecha y nombre debe estar en una de las fuentes citadas.
- No copiar texto de las fuentes: redacción propia.
