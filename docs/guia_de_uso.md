# Guía de uso

Cómo se trabaja con la aplicación, de principio a fin. Dentro de la web hay un resumen de esta guía en el botón **Instrucciones** de la cabecera (`frontend/src/pages/Instrucciones.jsx`); si cambia el flujo de uso, hay que actualizar las dos. Para instalarla, ver el [README](../README.md).

![Página de Instrucciones: la idea general y qué abarca la aplicación](img/08_instrucciones.png)

![Página de Instrucciones: el paso a paso](img/09_instrucciones_paso_a_paso.png)

## 1. Iniciar sesión

La pantalla de inicio de sesión tiene, a un lado, una breve explicación de qué hace la aplicación y, al otro, el formulario. Entra con el correo y la contraseña que te hayan dado. La sesión dura 8 horas; si caduca, la aplicación te devuelve a la pantalla de inicio de sesión. Si falla cinco veces seguidas con el mismo correo, el acceso se bloquea un minuto.

![Pantalla de inicio de sesión, con la explicación de la aplicación a la izquierda y el formulario a la derecha](img/01_login.png)

Los **administradores** ven además la pestaña **Usuarios**, donde crean cuentas, cambian contraseñas y roles, o desactivan cuentas.

![Pestaña Usuarios con el formulario para crear una cuenta](img/11_usuarios.png)

## 2. Cargar el conocimiento de la empresa (una vez, y cuando cambie)

Pestaña **Conocimiento corporativo**. Sube los documentos que describen lo que la empresa sabe hacer: metodologías, servicios, referencias de proyectos, perfiles del equipo, certificaciones, solvencia.

- Formatos: PDF (con texto, no escaneado), Word, Excel, PowerPoint, .txt y .md. Los formatos de Mac (Pages, Numbers, Keynote) hay que exportarlos antes a PDF o Office.
- Elige la categoría que mejor encaje; hoy es solo una etiqueta informativa.
- Cada documento aparece con su número de fragmentos. Si sale 0, el PDF no tenía texto.
- La **búsqueda por significado** de esa pantalla sirve para comprobar que el conocimiento está bien cargado: escribe una frase y mira si el primer resultado es el esperado. Los porcentajes de similitud suelen ser bajos (20-40 %); importa el orden, no el valor.

Un documento ambiguo o desactualizado empeora los resultados: la IA solo puede basarse en lo que está aquí.

![Conocimiento corporativo con los cinco documentos de demostración y la búsqueda por significado](img/03_conocimiento.png)

## 3. Analizar un pliego

1. En **Oportunidades**, crea una oportunidad (nombre y cliente) y ábrela.

![Lista de oportunidades con el formulario para crear una nueva](img/02_oportunidades.png)

2. **Sube el pliego** (PDF, Word, Excel o PowerPoint). Después, **pulsa el nombre del pliego** en la lista de documentos de la oportunidad: se abre su página, que es donde están la extracción de requisitos, el contraste y las mejoras.
3. Pulsa **Extraer requisitos con IA**. Tarda desde unos segundos hasta un par de minutos según el tamaño.
4. **Revisa los requisitos.** Cada uno muestra su categoría, si es obligatorio u opcional, su código y, desplegable, la **cita literal del pliego**. Si aparece el aviso «Cita no encontrada en el pliego», la IA ha parafraseado: compruébalo a mano.
   - **Aceptar** o **Rechazar** cada requisito. Los rechazados no cuentan en el contraste.
   - Los datos del contrato que no se pueden «cumplir» (presupuesto, plazo, puntuaciones) aparecen como **Informativo** y no se contrastan.
5. Pulsa **Contrastar con el conocimiento**. Para cada requisito, la IA busca en el conocimiento de la empresa y decide:
   - ✓ **Cumple**: las evidencias demuestran explícitamente que se cumple todo.
   - ◐ **Parcial**: se cumple en parte, o la evidencia es indirecta o insuficiente.
   - ✕ **Brecha**: no hay evidencia, o la evidencia dice que no se cumple.

   Cada veredicto lleva su justificación y las evidencias (fragmentos y documento de origen) desplegables.

   ![Requisito con su veredicto «Parcial», la justificación y las evidencias desplegadas](img/05_requisitos_evidencias.png)
6. **Corrige** lo que no te convenza con «Cambiar a»: el requisito queda marcado como corregido por una persona. Si repites el contraste, se pierden esas correcciones (te avisa antes).
7. **Filtra** por estado o por obligatorios y **descarga el Excel** para trabajar o compartir el resultado.

La barra de resumen y la revisión global quedan al principio de la página del pliego:

![Barra de resumen del contraste y revisión global de la oferta](img/04_contraste_resumen.png)

### Mejorar la oferta

Con el contraste hecho, pulsa **Proponer mejoras de la oferta**. La IA añade:
- Bajo cada requisito en **brecha** o **parcial**, una **mejora propuesta**: el tipo (aportar evidencia, comprometerse en la oferta, alianza o subcontratación, incorporar un recurso, o riesgo sin solución clara), el **riesgo**, la acción concreta y un **borrador de texto** para la oferta. Puedes editarlo con **Editar**.
- Una **revisión global** con el resumen de viabilidad, posibles incoherencias y posibles elementos diferenciales.

![Requisito en brecha con su mejora propuesta: tipo, riesgo, acción y borrador de texto desplegable](img/10_mejora_propuesta.png)

Son borradores: donde falta información verás `[COMPLETAR: ...]`, y lo que la empresa aún no tiene se presenta como algo por hacer. Revísalos siempre antes de usarlos. Si repites el contraste, la propuesta anterior se borra, porque dependía de él. El Excel incluye estas columnas y una hoja «Revisión global».

## 4. Viabilidad económica, resultado e histórico

Todo esto está en la página de la oportunidad, debajo de los pliegos. Aquí **no interviene la IA**: tú escribes los datos y el programa calcula.

En los campos de estos formularios verás una **«i»**: pasa el ratón por ella para leer qué significa el campo.

### Viabilidad económica
1. En **Costes**, pulsa **Añadir coste** y rellena concepto, tipo (personal, subcontratación, licencias, infraestructura, otros) e importe.
2. Indica el **precio de la oferta**, el porcentaje de **imprevistos** sobre los costes y tus márgenes: el **objetivo** (el que quieres lograr) y el **mínimo** (por debajo del cual no compensa).
3. Pulsa **Guardar y calcular**. Verás costes directos, imprevistos, coste total, margen (en € y en % del precio) y el precio necesario para lograr el margen objetivo.
4. **Veredicto**: *Viable* (margen ≥ objetivo), *Ajustada* (entre el mínimo y el objetivo) o *No viable* (por debajo del mínimo). Sin precio no hay veredicto.
5. La tabla de **escenarios** repite el cálculo con costes +10 %, costes +20 %, precio −5 % y precio −10 %, para ver cuánto aguanta la oferta.
6. Si el contraste técnico tiene brechas en requisitos obligatorios, se avisa: cubrirlas puede suponer costes que no estén en tu lista.

![Formulario de costes, precio y márgenes](img/06_viabilidad_costes.png)

![Resultado económico: veredicto, desglose y tabla de escenarios](img/07_viabilidad_resultado.png)

### Estado de la oferta y histórico del cliente
1. En **Estado de la oferta** indica si está en preparación, presentada, ganada, perdida o descartada, el importe ofertado y notas (motivo del resultado, lecciones aprendidas). Pulsa **Guardar estado**.
2. **Histórico del cliente** lista las demás oportunidades con el mismo cliente (se comparan los nombres sin distinguir mayúsculas ni espacios sobrantes: escríbelo siempre igual), con su estado, importe y notas. La **tasa de éxito** es ganadas / (ganadas + perdidas); las demás no cuentan.
3. **Ver textos reutilizables** muestra los borradores de texto de las mejoras (apartado «Mejorar la oferta») de esa oferta anterior, para consultarlos y adaptarlos. Son borradores: revísalos antes de usarlos.

## 5. Cómo interpretar el resultado

- La barra de resumen cuenta solo los requisitos evaluables (sin rechazados ni informativos) y avisa de cuántas brechas son en requisitos **obligatorios**: son las que importan antes de decidir si se presenta una oferta.
- Una brecha puede significar dos cosas: la empresa no lo hace, **o** no está documentado en el conocimiento cargado. Si crees que se cumple, la solución suele ser subir el documento que lo demuestra y repetir el contraste.
- La IA no es determinista: dos ejecuciones pueden diferir en algún requisito límite. Por eso la última palabra es siempre de una persona.

## 6. Cuánto cuesta

Cada extracción y cada contraste hacen llamadas a la API de Anthropic, que se facturan por uso. Con el modelo por defecto, un pliego de decenas de requisitos tarda del orden de uno o dos minutos. El gasto real se consulta en la consola de Anthropic (apartado de uso). Los embeddings se calculan en local y no cuestan nada.

## 7. Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| «No se puede conectar con el backend» | El backend o Docker no están arrancados. |
| «Sesión no válida o caducada» | Pasaron 8 horas, o el backend se reinició sin `JWT_SECRET` definido. Vuelve a iniciar sesión. |
| «La clave de la API de Anthropic no es válida» | `LLM_API_KEY` mal copiada o vacía en `.env`; reinicia el backend. |
| Un documento sale con 0 fragmentos o «sin texto» | Es un PDF escaneado (imagen). La aplicación no hace OCR. |
| «Formato no admitido» | Pages, Numbers, Keynote, .doc, .xls o .ppt antiguos: expórtalos a PDF o a .docx, .xlsx, .pptx. |
| «Ya hay requisitos / ya hay un contraste» | Repetir pide confirmación porque sustituye lo anterior. |
