# Prototipo público

Pantallas aisladas de actividades y vendedores, más fichas completa y compacta de objeto. Usan tres definiciones de actividad, tres vendedores y artículos posibles de la captura 2 del Manifest. Nombres, lugares disponibles y rutas de imagen proceden de esa captura; los textos explicativos y los valores «no registrado» son editoriales. La ficha de objeto de Actividades no está asociada como recompensa a esas actividades. Los ocho ejemplos por vendedor proceden de su `itemList`, pero no representan existencias actuales. No hay estado en vivo ni API pública.

## Ejecutar

Con Node 24:

```sh
npm install
npm run dev
```

Abrir `http://127.0.0.1:5173/` para Actividades y `http://127.0.0.1:5173/vendors` para Vendedores. Añadir `?lang=en` para inglés. `npm test`, `npm run check` y `npm run build` verifican datos, componentes y empaquetado.

Consulta [dirección visual](../docs/design/public-ui.md) y [ADR propuesto](../docs/adr/0012-public-web-interface.md). Este directorio no se despliega en producción.
