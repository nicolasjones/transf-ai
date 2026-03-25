"""
Biblioteca de gaps por industria — Transf-AI
Mercado: Argentina | Empresas: Pequeñas y medianas (10-300 empleados)
Versión: 1.0

Estructura de cada gap:
  - proceso: nombre del proceso crítico
  - descripcion: qué es y por qué importa
  - señales_de_ausencia: frases o patrones que indican que el proceso está roto o no existe
  - preguntas: preguntas específicas para cubrir el gap en la próxima entrevista
  - areas_a_entrevistar: qué áreas deben participar
  - impacto_si_no_se_resuelve: consecuencia operativa/financiera real
  - urgencia: "Alta" | "Media" | "Baja"
  - cuadrante: "Proceso" | "Tecnología" | "Datos" | "Persona"
  - sistemas_relacionados: sistemas típicos donde vive este proceso
"""

GAPS_POR_INDUSTRIA = {

    # ─────────────────────────────────────────────────────────────────
    # DISTRIBUCIÓN Y LOGÍSTICA
    # ─────────────────────────────────────────────────────────────────
    "distribucion_logistica": {
        "descripcion": "Empresas que compran, almacenan y distribuyen productos a clientes B2B o B2C. Incluye mayoristas, distribuidoras de consumo masivo, operadores logísticos.",
        "tamaño_tipico_arg": "20-150 empleados",
        "sistemas_comunes_arg": ["Tango Gestión", "Bejerman", "Tango Stock", "Excel", "WhatsApp", "Sistema propio"],
        "gaps": [
            {
                "proceso": "Trazabilidad de entregas en última milla",
                "descripcion": "Seguimiento del estado de cada entrega desde que sale del depósito hasta que el cliente la recibe y firma.",
                "señales_de_ausencia": [
                    "No sabemos dónde está el camión hasta que llama el chofer",
                    "Los clientes llaman a preguntar si llegó el pedido",
                    "No tenemos registro de si el cliente firmó la entrega",
                    "Los reclamos de no-entrega los resolvemos a ojo"
                ],
                "preguntas": [
                    "¿Cómo saben en tiempo real si una entrega fue exitosa o fracasó?",
                    "¿Qué pasa cuando un chofer no puede entregar? ¿Cómo se registra y quién se entera?",
                    "¿El cliente recibe alguna notificación cuando su pedido sale en camino?",
                    "¿Tienen registro digital de la firma de recepción o es papel?"
                ],
                "areas_a_entrevistar": ["Logística", "Atención al cliente", "Ventas"],
                "impacto_si_no_se_resuelve": "Reclamos sin datos, reentregas costosas sin registro, imposibilidad de medir KPIs de entrega, disputas con clientes sin evidencia.",
                "urgencia": "Alta",
                "cuadrante": "Tecnología",
                "sistemas_relacionados": ["TMS", "App de choferes", "WMS"]
            },
            {
                "proceso": "Gestión de devoluciones y mercadería en mal estado",
                "descripcion": "Proceso desde que el cliente rechaza o devuelve mercadería hasta que se acredita, se reingresa al stock o se da de baja.",
                "señales_de_ausencia": [
                    "Las devoluciones las manejamos a mano",
                    "No siempre sabemos si la mercadería devuelta volvió al depósito",
                    "Las notas de crédito tardan semanas",
                    "No tenemos claro cuánto perdemos por devoluciones"
                ],
                "preguntas": [
                    "Cuando un cliente rechaza o devuelve mercadería, ¿cuál es el proceso paso a paso?",
                    "¿Cómo se registra la devolución? ¿Quién la aprueba?",
                    "¿La mercadería devuelta vuelve al stock disponible o va a cuarentena?",
                    "¿Cuánto tiempo pasa entre la devolución y la nota de crédito al cliente?"
                ],
                "areas_a_entrevistar": ["Logística", "Administración", "Ventas", "Depósito"],
                "impacto_si_no_se_resuelve": "Stock irreal, clientes insatisfechos por demora en créditos, pérdida de mercadería no registrada.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["ERP", "WMS", "Excel"]
            },
            {
                "proceso": "Planificación de rutas y capacidad de flota",
                "descripcion": "Cómo se asignan pedidos a vehículos y choferes, y cómo se optimiza el recorrido.",
                "señales_de_ausencia": [
                    "Las rutas las arma el supervisor de memoria",
                    "A veces mandamos dos camiones a la misma zona",
                    "No sabemos si los camiones van llenos o a la mitad",
                    "Los choferes deciden el orden de entrega ellos mismos"
                ],
                "preguntas": [
                    "¿Cómo se decide qué pedidos van en qué camión cada día?",
                    "¿Cómo se optimiza el recorrido? ¿Hay algún criterio o herramienta?",
                    "¿Saben cuál es la capacidad real de ocupación promedio de su flota?",
                    "¿Qué pasa cuando un vehículo se rompe el día de reparto?"
                ],
                "areas_a_entrevistar": ["Logística", "Operaciones"],
                "impacto_si_no_se_resuelve": "Costo de flete elevado, entregas tardías, baja utilización de flota.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["TMS", "Google Maps", "Excel", "Sistema propio"]
            },
            {
                "proceso": "Conciliación de inventario entre sistema y depósito físico",
                "descripcion": "Qué tan frecuente y riguroso es el proceso de verificar que el stock en el sistema coincide con el stock físico real.",
                "señales_de_ausencia": [
                    "El sistema dice una cosa y en el depósito hay otra",
                    "Hacemos inventario una vez al año",
                    "Los ajustes de stock los hacemos a ojo",
                    "Vendemos cosas que no tenemos o tenemos cosas que no sabemos"
                ],
                "preguntas": [
                    "¿Con qué frecuencia hacen recuento físico de stock?",
                    "¿Cómo se registran las diferencias entre sistema y realidad?",
                    "¿Quién tiene autorización para hacer ajustes de stock en el sistema?",
                    "¿Tienen identificado qué productos tienen más diferencias históricamente?"
                ],
                "areas_a_entrevistar": ["Depósito", "Administración", "Sistemas"],
                "impacto_si_no_se_resuelve": "Promesas de entrega incumplidas, pérdidas no registradas, dificultad para detectar robos o mermas.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["ERP", "WMS", "Excel"]
            },
            {
                "proceso": "Gestión de cobranzas y cuentas corrientes de clientes",
                "descripcion": "Seguimiento de facturas vencidas, gestión de mora y proceso de cobranza.",
                "señales_de_ausencia": [
                    "No tenemos un proceso claro para cobrar lo vencido",
                    "El vendedor es el que cobra y a veces no rinde",
                    "No sabemos bien cuánto nos deben en total",
                    "Los clientes pagan cuando quieren"
                ],
                "preguntas": [
                    "¿Cómo se hace el seguimiento de facturas vencidas?",
                    "¿Quién tiene a cargo las cobranzas? ¿El vendedor, administración, o ambos?",
                    "¿Tienen algún límite de crédito por cliente? ¿Cómo se controla?",
                    "¿Qué pasa con un cliente que debe hace 60 días? ¿Hay un proceso definido?"
                ],
                "areas_a_entrevistar": ["Administración", "Ventas", "Dirección"],
                "impacto_si_no_se_resuelve": "Problemas de flujo de caja, clientes con deuda creciente sin control, conflictos entre áreas comercial y administrativa.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["ERP", "Excel", "Tango Cobranzas"]
            },
            {
                "proceso": "Medición de KPIs operativos (OTIF, fill rate, días de stock)",
                "descripcion": "Si la empresa mide y monitorea regularmente los indicadores clave del negocio de distribución.",
                "señales_de_ausencia": [
                    "No tenemos tablero de métricas",
                    "No sabemos cuántos pedidos entregamos a tiempo",
                    "El reporte lo arma alguien a mano cada mes",
                    "Tomamos decisiones por intuición"
                ],
                "preguntas": [
                    "¿Qué métricas miran regularmente para saber si la operación está bien?",
                    "¿Cómo saben cuántos pedidos se entregan a tiempo y completos (OTIF)?",
                    "¿Tienen dashboards o tableros disponibles para la dirección?",
                    "¿Con qué frecuencia la dirección revisa indicadores operativos?"
                ],
                "areas_a_entrevistar": ["Dirección", "Operaciones", "Sistemas"],
                "impacto_si_no_se_resuelve": "Decisiones reactivas, incapacidad de detectar problemas antes de que escalen, dificultad para negociar con proveedores o clientes.",
                "urgencia": "Media",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["BI", "Excel", "ERP"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # MANUFACTURA / INDUSTRIA
    # ─────────────────────────────────────────────────────────────────
    "manufactura_industria": {
        "descripcion": "Empresas que producen bienes físicos. Incluye metalmecánica, alimentos, plásticos, textil, químicos, electrónica.",
        "tamaño_tipico_arg": "30-200 empleados",
        "sistemas_comunes_arg": ["Tango Gestión", "SAP B1", "Excel", "Sistema propio de planta", "ERP genérico"],
        "gaps": [
            {
                "proceso": "Planificación de producción (MRP / schedule)",
                "descripcion": "Cómo se decide qué producir, en qué cantidad y cuándo, en función de la demanda y los materiales disponibles.",
                "señales_de_ausencia": [
                    "Producimos lo que nos pide el cliente el mismo día",
                    "No tenemos plan de producción semanal o mensual",
                    "El jefe de planta decide qué producir en base a su experiencia",
                    "A veces tenemos materia prima parada y a veces nos falta"
                ],
                "preguntas": [
                    "¿Cómo se decide qué producir y en qué cantidad cada semana?",
                    "¿Tienen en cuenta el stock de materia prima al planificar?",
                    "¿Con cuánta anticipación saben qué van a producir la semana siguiente?",
                    "¿Quién valida el plan de producción antes de ejecutarlo?"
                ],
                "areas_a_entrevistar": ["Producción", "Comercial", "Compras", "Dirección"],
                "impacto_si_no_se_resuelve": "Sobre o subproducción, stockouts de materia prima, incumplimiento de fechas de entrega, costos de urgencia.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["ERP", "MES", "Excel"]
            },
            {
                "proceso": "Control de calidad y trazabilidad de lotes",
                "descripcion": "Proceso de inspección de calidad durante y después de la producción, y capacidad de rastrear qué materiales entraron en qué producto.",
                "señales_de_ausencia": [
                    "El control de calidad lo hace el operario de memoria",
                    "Si hay un reclamo no podemos saber de qué lote viene",
                    "No tenemos registros de los controles de calidad",
                    "Los rechazos de calidad los anotamos en papel"
                ],
                "preguntas": [
                    "¿Cómo documentan los controles de calidad en cada etapa?",
                    "Si un cliente reclama un defecto, ¿pueden rastrear de qué lote de producción viene?",
                    "¿Qué pasa con el producto rechazado? ¿Cómo se registra y procesa?",
                    "¿Tienen indicadores de tasa de rechazo por producto o por línea?"
                ],
                "areas_a_entrevistar": ["Calidad", "Producción", "Comercial"],
                "impacto_si_no_se_resuelve": "Incapacidad de responder reclamos, riesgo regulatorio, retrabajo no medido, pérdida de clientes exigentes.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["QMS", "MES", "Excel", "Papel"]
            },
            {
                "proceso": "Mantenimiento preventivo de equipos",
                "descripcion": "Si hay un plan de mantenimiento preventivo o todo es correctivo (se repara cuando se rompe).",
                "señales_de_ausencia": [
                    "Arreglamos las máquinas cuando se rompen",
                    "No tenemos historial de fallas de los equipos",
                    "El mecánico es el único que sabe el estado de cada máquina",
                    "Las paradas de producción por rotura son frecuentes"
                ],
                "preguntas": [
                    "¿Tienen un plan de mantenimiento preventivo para los equipos críticos?",
                    "¿Cómo registran las intervenciones de mantenimiento?",
                    "¿Saben cuánto tiempo de producción pierden por paradas no planificadas?",
                    "¿Quién lleva el historial técnico de cada máquina?"
                ],
                "areas_a_entrevistar": ["Mantenimiento", "Producción", "Dirección"],
                "impacto_si_no_se_resuelve": "Paradas de línea costosas, vida útil reducida de equipos, incumplimiento de entregas, costos de reparación de urgencia.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CMMS", "Excel", "Papel"]
            },
            {
                "proceso": "Costeo de producción por producto",
                "descripcion": "Si la empresa conoce el costo real de producir cada SKU, incluyendo materia prima, mano de obra y overhead.",
                "señales_de_ausencia": [
                    "No sabemos exactamente cuánto nos cuesta hacer cada producto",
                    "El precio lo calculamos con un margen sobre el costo de materiales",
                    "No tenemos estructura de costos actualizada",
                    "Si sube una materia prima no sabemos cuánto impacta en cada producto"
                ],
                "preguntas": [
                    "¿Tienen calculado el costo de producción de cada producto?",
                    "¿Incluye ese costo la mano de obra y los gastos de estructura?",
                    "¿Cómo actualizan los costos cuando cambian los precios de los insumos?",
                    "¿Pueden saber si un pedido puntual es rentable antes de aceptarlo?"
                ],
                "areas_a_entrevistar": ["Administración", "Producción", "Dirección"],
                "impacto_si_no_se_resuelve": "Precios mal calculados, ventas a pérdida sin saberlo, incapacidad de negociar con clientes grandes.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["ERP", "Excel", "Sistema de costos"]
            },
            {
                "proceso": "Gestión de compras y abastecimiento de insumos",
                "descripcion": "Proceso de aprovisionamiento, relación con proveedores y gestión de lead times.",
                "señales_de_ausencia": [
                    "Compramos cuando nos quedamos sin stock",
                    "No tenemos proveedores alternativos para insumos críticos",
                    "Las compras dependen de una sola persona",
                    "No negociamos precios regularmente con los proveedores"
                ],
                "preguntas": [
                    "¿Cómo saben cuándo hay que comprar un insumo?",
                    "¿Tienen punto de reorden definido para los materiales críticos?",
                    "¿Tienen al menos dos proveedores para los insumos más importantes?",
                    "¿Cómo documentan y aprueban las órdenes de compra?"
                ],
                "areas_a_entrevistar": ["Compras", "Producción", "Administración"],
                "impacto_si_no_se_resuelve": "Paradas por falta de material, dependencia de un proveedor único, costos elevados por compras de urgencia.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["ERP", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # RETAIL / COMERCIO MINORISTA
    # ─────────────────────────────────────────────────────────────────
    "retail_comercio": {
        "descripcion": "Empresas que venden productos directamente al consumidor final. Incluye cadenas de locales, tiendas físicas con e-commerce, franquicias.",
        "tamaño_tipico_arg": "10-100 empleados",
        "sistemas_comunes_arg": ["Rever", "Bejerman", "TiendaNube", "Mercado Shops", "Excel", "Sistema propio de punto de venta"],
        "gaps": [
            {
                "proceso": "Integración entre stock físico y stock online",
                "descripcion": "Si el inventario de los locales físicos y el e-commerce están sincronizados en tiempo real.",
                "señales_de_ausencia": [
                    "A veces vendemos online algo que no tenemos en stock",
                    "El stock del local y el del sitio los manejamos por separado",
                    "Tenemos que actualizar el stock a mano en cada canal",
                    "Cuando llega un pedido online a veces el producto ya se vendió en el local"
                ],
                "preguntas": [
                    "¿El stock que muestra la tienda online es el mismo que el físico en tiempo real?",
                    "¿Cómo actualizan el stock en los distintos canales cuando se hace una venta?",
                    "¿Tienen un sistema centralizado de inventario o cada canal tiene el suyo?",
                    "¿Con qué frecuencia tienen cancelaciones de pedidos online por falta de stock?"
                ],
                "areas_a_entrevistar": ["Operaciones", "E-commerce", "Depósito"],
                "impacto_si_no_se_resuelve": "Cancelaciones de pedidos online, clientes insatisfechos, penalizaciones en Mercado Libre u otras plataformas, pérdida de reputación.",
                "urgencia": "Alta",
                "cuadrante": "Tecnología",
                "sistemas_relacionados": ["ERP", "TiendaNube", "Mercado Libre", "POS"]
            },
            {
                "proceso": "Gestión de reposición y surtido por local",
                "descripcion": "Cómo se decide qué reponer en cada local, en qué cantidad y cuándo.",
                "señales_de_ausencia": [
                    "El encargado de cada local decide qué pedir",
                    "No tenemos análisis de qué productos rotan más por local",
                    "A veces hay productos con sobrestock y otros que siempre faltan",
                    "Las decisiones de compra las tomamos por intuición"
                ],
                "preguntas": [
                    "¿Cómo deciden cuánto pedir de cada producto para cada local?",
                    "¿Tienen análisis de rotación por SKU y por punto de venta?",
                    "¿Miden el porcentaje de quiebre de góndola (stockout)?",
                    "¿Quién toma la decisión de discontinuar un producto?"
                ],
                "areas_a_entrevistar": ["Compras", "Operaciones", "Gerencia de locales"],
                "impacto_si_no_se_resuelve": "Capital inmovilizado en productos de baja rotación, pérdida de ventas por quiebres, liquidaciones frecuentes.",
                "urgencia": "Media",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["ERP", "POS", "BI", "Excel"]
            },
            {
                "proceso": "Experiencia de cliente y posventa",
                "descripcion": "Cómo se gestiona el seguimiento post-compra, los reclamos y la fidelización.",
                "señales_de_ausencia": [
                    "No tenemos registro de los reclamos de clientes",
                    "No sabemos cuántos clientes repiten compra",
                    "El cliente que tiene un problema habla con quien lo atiende y listo",
                    "No medimos NPS o satisfacción"
                ],
                "preguntas": [
                    "¿Cómo registran los reclamos y consultas de clientes?",
                    "¿Saben qué porcentaje de sus clientes vuelve a comprar?",
                    "¿Tienen algún programa de fidelización o base de datos de clientes?",
                    "¿Cómo se enteran cuando un cliente está insatisfecho?"
                ],
                "areas_a_entrevistar": ["Atención al cliente", "Marketing", "Dirección"],
                "impacto_si_no_se_resuelve": "Pérdida de clientes sin saber por qué, imposibilidad de medir LTV, sin base para campañas de retención.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CRM", "Excel", "WhatsApp"]
            },
            {
                "proceso": "Análisis de rentabilidad por local y por categoría",
                "descripcion": "Si se mide la rentabilidad de cada punto de venta y cada línea de productos por separado.",
                "señales_de_ausencia": [
                    "Vemos el resultado consolidado pero no por local",
                    "No sabemos qué categorías son más rentables",
                    "Todos los locales se gestionan igual aunque algunos sean más grandes",
                    "No tenemos P&L por sucursal"
                ],
                "preguntas": [
                    "¿Pueden ver la rentabilidad de cada local por separado?",
                    "¿Saben qué categorías de producto tienen mejor margen?",
                    "¿Tienen definidos objetivos de venta individuales por local?",
                    "¿Cómo deciden si cerrar o expandir un local?"
                ],
                "areas_a_entrevistar": ["Administración", "Dirección", "Gerencia de locales"],
                "impacto_si_no_se_resuelve": "Locales deficitarios subsidiados por los rentables, sin información para tomar decisiones de expansión o cierre.",
                "urgencia": "Media",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["ERP", "BI", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # SERVICIOS FINANCIEROS / FINTECH
    # ─────────────────────────────────────────────────────────────────
    "servicios_financieros_fintech": {
        "descripcion": "Empresas de servicios financieros, seguros, préstamos, pagos, inversiones. Incluye brokers, productores de seguros, fintech de crédito, casas de cambio.",
        "tamaño_tipico_arg": "10-80 empleados",
        "sistemas_comunes_arg": ["Sistema propio", "Excel", "CRM genérico", "Salesforce (empresas más grandes)", "Google Sheets"],
        "gaps": [
            {
                "proceso": "Onboarding digital de clientes (KYC)",
                "descripcion": "Proceso de alta de nuevos clientes con validación de identidad y cumplimiento regulatorio (BCRA, CNV, UIF según aplique).",
                "señales_de_ausencia": [
                    "El alta de clientes se hace a mano con documentación en papel",
                    "Tardamos días en aprobar a un cliente nuevo",
                    "No tenemos proceso digital de validación de identidad",
                    "El cumplimiento lo manejamos con planillas"
                ],
                "preguntas": [
                    "¿Cuánto tiempo lleva dar de alta a un cliente nuevo desde que se contacta?",
                    "¿Cómo validan la identidad del cliente? ¿Hay algún paso digital?",
                    "¿Cómo documentan el cumplimiento regulatorio (BCRA, UIF, AFIP)?",
                    "¿Tienen proceso para clientes PEP o de alto riesgo?"
                ],
                "areas_a_entrevistar": ["Operaciones", "Compliance", "Tecnología"],
                "impacto_si_no_se_resuelve": "Fricción en la conversión de clientes, riesgo regulatorio, imposibilidad de escalar sin agregar personal.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CRM", "Sistema propio", "APIs de validación"]
            },
            {
                "proceso": "Motor de scoring / evaluación de riesgo crediticio",
                "descripcion": "Cómo se evalúa la capacidad y voluntad de pago de un cliente antes de otorgar crédito.",
                "señales_de_ausencia": [
                    "La aprobación la decide un analista a ojo",
                    "Consultamos Veraz pero no tenemos modelo propio",
                    "No tenemos criterios documentados de aprobación",
                    "La tasa de mora es alta y no sabemos por qué"
                ],
                "preguntas": [
                    "¿Qué variables usan para decidir si aprobar un crédito?",
                    "¿Tienen modelo de scoring propio o usan bureaus externos?",
                    "¿Cómo miden la performance de sus decisiones crediticias?",
                    "¿Quién puede aprobar un crédito y hasta qué monto sin escalar?"
                ],
                "areas_a_entrevistar": ["Riesgo", "Operaciones", "Dirección"],
                "impacto_si_no_se_resuelve": "Mora elevada, inconsistencia en decisiones, incapacidad de automatizar y escalar la originación.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Sistema de scoring", "Veraz/Nosis", "Excel"]
            },
            {
                "proceso": "Gestión de cartera morosa y cobranza",
                "descripcion": "Proceso de seguimiento y recupero de créditos en mora.",
                "señales_de_ausencia": [
                    "La cobranza la hace cada asesor de sus propios clientes",
                    "No tenemos workflow de cobranza por tramo de mora",
                    "No sabemos la tasa de recupero de cartera vencida",
                    "Mandamos cartas pero no medimos su efectividad"
                ],
                "preguntas": [
                    "¿Tienen definido un flujo de cobranza según los días de mora?",
                    "¿Quién gestiona la cobranza y cómo se coordina con las otras áreas?",
                    "¿Miden la tasa de recupero por tramo de mora?",
                    "¿En qué momento un crédito pasa a gestión judicial o se provisiona?"
                ],
                "areas_a_entrevistar": ["Cobranzas", "Riesgo", "Legal"],
                "impacto_si_no_se_resuelve": "Pérdida de cartera recuperable, deterioro del portfolio, impacto en resultado.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["Sistema de cobranzas", "CRM", "Excel"]
            },
            {
                "proceso": "Conciliación de operaciones y cierres contables",
                "descripcion": "Proceso de conciliación diaria/mensual entre los sistemas operativos y la contabilidad.",
                "señales_de_ausencia": [
                    "El cierre contable nos lleva días",
                    "Hay diferencias entre lo que dice el sistema y la contabilidad",
                    "La conciliación la hace una persona a mano en Excel",
                    "No tenemos cierres diarios automatizados"
                ],
                "preguntas": [
                    "¿Cómo concilian las operaciones del sistema con la contabilidad?",
                    "¿Cuánto tiempo lleva el cierre mensual?",
                    "¿Existen diferencias recurrentes que se ajustan manualmente?",
                    "¿El sistema operativo está integrado con el sistema contable?"
                ],
                "areas_a_entrevistar": ["Administración", "Contabilidad", "Tecnología"],
                "impacto_si_no_se_resuelve": "Riesgo regulatorio, cierres tardíos, errores en reportes a organismos de control.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["Core financiero", "Sistema contable", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # AGRO / AGROINDUSTRIA
    # ─────────────────────────────────────────────────────────────────
    "agro_agroindustria": {
        "descripcion": "Empresas del sector agropecuario y agroindustrial. Incluye productores, acopios, exportadores, cooperativas, empresas de insumos agropecuarios.",
        "tamaño_tipico_arg": "10-100 empleados",
        "sistemas_comunes_arg": ["Agrosoft", "Colossus", "Excel", "AgroMás", "Sistema propio"],
        "gaps": [
            {
                "proceso": "Trazabilidad de lotes y campos",
                "descripcion": "Capacidad de registrar qué se aplicó, cuándo y dónde en cada lote, y vincular eso con los rendimientos obtenidos.",
                "señales_de_ausencia": [
                    "Los cuadernos de campo son de papel",
                    "No podemos saber qué tratamientos tuvo un lote específico",
                    "Los rindes no los vinculamos con las prácticas aplicadas",
                    "Si necesitamos certificar algo no tenemos la trazabilidad"
                ],
                "preguntas": [
                    "¿Cómo registran las aplicaciones (agroquímicos, fertilizantes) por lote?",
                    "¿Pueden vincular el rinde de una campaña con las prácticas agronómicas aplicadas?",
                    "¿Tienen registro digital de las labores de cada campo?",
                    "¿Están en condiciones de certificar algún estándar de trazabilidad si se lo pide un comprador?"
                ],
                "areas_a_entrevistar": ["Agronomía", "Operaciones", "Dirección"],
                "impacto_si_no_se_resuelve": "Imposibilidad de certificar calidad, dificultad para acceder a mercados premium, sin base para análisis de rentabilidad por lote.",
                "urgencia": "Media",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Plataforma agronómica", "GIS", "Excel"]
            },
            {
                "proceso": "Gestión de contratos forward y posición de mercado",
                "descripcion": "Cómo se administran los contratos de venta forward y la exposición al precio de commodities.",
                "señales_de_ausencia": [
                    "Los contratos los manejamos en Excel o papel",
                    "No tenemos visibilidad de nuestra posición total en tiempo real",
                    "No cruzamos lo que vendemos forward con lo que tenemos en existencia",
                    "Las decisiones de venta las toma el dueño sin información consolidada"
                ],
                "preguntas": [
                    "¿Cómo registran y hacen seguimiento de los contratos de venta forward?",
                    "¿Pueden ver en cualquier momento cuánto tienen comprometido vs disponible?",
                    "¿Tienen alguna herramienta para analizar precios y tomar decisiones de venta?",
                    "¿Cómo gestionan la exposición a tipo de cambio en los contratos en dólares?"
                ],
                "areas_a_entrevistar": ["Comercial", "Administración", "Dirección"],
                "impacto_si_no_se_resuelve": "Riesgo de sobre-comprometer producción, pérdidas por decisiones de precio sin información, exposición cambiaria no gestionada.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Sistema de granos", "Excel", "Bloomberg/InfoCampo"]
            },
            {
                "proceso": "Control de inventarios de acopio e insumos",
                "descripcion": "Gestión del stock de granos en acopio y de insumos agropecuarios.",
                "señales_de_ausencia": [
                    "El inventario de granos lo lleva el responsable de acopio en planillas",
                    "No sabemos exactamente cuánto insumo tenemos en cada depósito",
                    "Los movimientos de stock los registramos después de varios días",
                    "Hubo diferencias entre lo que dice el sistema y el inventario físico"
                ],
                "preguntas": [
                    "¿Cómo llevan el control del stock de granos y calidades en acopio?",
                    "¿El inventario de insumos está en tiempo real o se actualiza periódicamente?",
                    "¿Con qué frecuencia hacen recuento físico para verificar el sistema?",
                    "¿Tienen trazabilidad de quién hizo cada movimiento de stock?"
                ],
                "areas_a_entrevistar": ["Acopio", "Administración", "Operaciones"],
                "impacto_si_no_se_resuelve": "Diferencias de inventario no explicadas, dificultad para cumplir contratos, pérdidas por merma no medida.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Sistema de acopio", "ERP", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # SALUD / CLÍNICAS / FARMACÉUTICA
    # ─────────────────────────────────────────────────────────────────
    "salud_clinicas_farma": {
        "descripcion": "Prestadores de salud, clínicas, sanatorios, centros de diagnóstico, farmacias, distribuidoras farmacéuticas.",
        "tamaño_tipico_arg": "15-200 empleados",
        "sistemas_comunes_arg": ["HIS propio", "Gestor de turnos", "Excel", "Sistema de facturación a obras sociales"],
        "gaps": [
            {
                "proceso": "Historia clínica electrónica y acceso unificado al paciente",
                "descripcion": "Si existe una historia clínica digital integrada accesible por todos los profesionales que atienden al mismo paciente.",
                "señales_de_ausencia": [
                    "Cada médico tiene sus propias anotaciones en papel o en su computadora",
                    "Si un paciente fue atendido en otro servicio no podemos ver esa historia",
                    "Los resultados de laboratorio no se integran con la historia clínica",
                    "En guardia no pueden ver la historia del paciente"
                ],
                "preguntas": [
                    "¿Todos los médicos de la institución acceden a la misma historia clínica del paciente?",
                    "¿Los resultados de laboratorio e imágenes se integran automáticamente a la historia?",
                    "¿Pueden acceder a la historia en tiempo real desde cualquier servicio o piso?",
                    "¿Tienen historia clínica electrónica certificada o están en proceso de implementación?"
                ],
                "areas_a_entrevistar": ["Dirección médica", "Sistemas", "Enfermería", "Admisión"],
                "impacto_si_no_se_resuelve": "Riesgo clínico por información fragmentada, duplicación de estudios, dificultad de auditoría médica.",
                "urgencia": "Alta",
                "cuadrante": "Tecnología",
                "sistemas_relacionados": ["HIS", "LIS", "RIS/PACS", "Sistema de turnos"]
            },
            {
                "proceso": "Facturación y auditoría de obras sociales y prepagas",
                "descripcion": "Proceso de facturación a financiadores, seguimiento de rechazos y recupero de deuda.",
                "señales_de_ausencia": [
                    "Los rechazos de obras sociales los manejamos a mano",
                    "No sabemos cuánto tenemos pendiente de cobro de cada financiador",
                    "La facturación tarda muchos días en cerrarse",
                    "Perdemos plata por prestaciones no facturadas o mal codificadas"
                ],
                "preguntas": [
                    "¿Cuántos días tarda el ciclo de facturación desde la prestación hasta la presentación?",
                    "¿Tienen proceso automatizado para controlar que todo lo prestado se facturó?",
                    "¿Cómo hacen seguimiento de los rechazos y las deudas por financiador?",
                    "¿Saben cuál es su tasa de rechazo por obra social?"
                ],
                "areas_a_entrevistar": ["Facturación", "Administración", "Dirección"],
                "impacto_si_no_se_resuelve": "Pérdida de ingresos por prestaciones no cobradas, flujo de caja comprometido, alto DSO.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["Sistema de facturación", "HIS", "Excel"]
            },
            {
                "proceso": "Gestión de stock de insumos y medicamentos críticos",
                "descripcion": "Control de vencimientos, stock mínimo y trazabilidad de insumos y medicamentos de uso crítico.",
                "señales_de_ausencia": [
                    "A veces nos quedamos sin insumos críticos en guardia",
                    "El control de vencimientos lo hace alguien a mano",
                    "No tenemos alertas automáticas de stock bajo",
                    "No podemos rastrear qué insumo se usó con qué paciente"
                ],
                "preguntas": [
                    "¿Cómo controlan los vencimientos de medicamentos e insumos?",
                    "¿Tienen stock mínimo definido con alerta automática para insumos críticos?",
                    "¿Pueden rastrear qué lote de un insumo se utilizó en qué paciente?",
                    "¿Con qué frecuencia tuvieron desabastecimiento de algo crítico el último año?"
                ],
                "areas_a_entrevistar": ["Farmacia", "Enfermería", "Administración"],
                "impacto_si_no_se_resuelve": "Riesgo clínico, pérdidas por vencimientos, dificultad de auditoría sanitaria.",
                "urgencia": "Alta",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["Sistema de farmacia", "WMS", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN / REAL ESTATE
    # ─────────────────────────────────────────────────────────────────
    "construccion_real_estate": {
        "descripcion": "Constructoras, desarrolladoras inmobiliarias, inmobiliarias, empresas de arquitectura e ingeniería.",
        "tamaño_tipico_arg": "10-100 empleados",
        "sistemas_comunes_arg": ["Excel", "Project", "SAP B1 (grandes)", "Sistema propio", "CRM básico"],
        "gaps": [
            {
                "proceso": "Gestión de costos y avance de obra en tiempo real",
                "descripcion": "Control de costos reales vs presupuesto y avance físico vs planificado en proyectos de construcción.",
                "señales_de_ausencia": [
                    "Sabemos cómo vamos en costos cuando se cierra el mes",
                    "El presupuesto original no refleja los cambios que hubo",
                    "No podemos cruzar el avance físico con el gasto real",
                    "Los certificados de avance los hacemos a ojo del jefe de obra"
                ],
                "preguntas": [
                    "¿Con qué frecuencia actualizan el costo proyectado a terminación de cada obra?",
                    "¿Cómo registran los cambios de alcance y adicionales durante la obra?",
                    "¿Pueden cruzar el avance físico de la obra con el gasto ejecutado hasta la fecha?",
                    "¿Quién aprueba los certificados de avance y qué documentación respalda esa aprobación?"
                ],
                "areas_a_entrevistar": ["Obra", "Administración", "Dirección"],
                "impacto_si_no_se_resuelve": "Obras que se pasan del presupuesto sin alertas tempranas, pérdida de rentabilidad, conflictos con inversores o clientes.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["ERP de construcción", "Excel", "MS Project"]
            },
            {
                "proceso": "CRM y pipeline de ventas inmobiliarias",
                "descripcion": "Gestión de leads, seguimiento de oportunidades y proceso de venta de unidades o proyectos.",
                "señales_de_ausencia": [
                    "Los leads los maneja cada vendedor en su cabeza o en papel",
                    "No sabemos cuántos leads tenemos en total ni en qué etapa",
                    "Perdimos clientes porque nadie los llamó a tiempo",
                    "No tenemos tasa de conversión calculada"
                ],
                "preguntas": [
                    "¿Cómo registran los contactos interesados en sus proyectos?",
                    "¿Tienen visibilidad del pipeline completo de ventas en un solo lugar?",
                    "¿Saben cuánto tarda en promedio cerrar una venta desde el primer contacto?",
                    "¿Cómo hacen seguimiento de los leads que no compraron en el corto plazo?"
                ],
                "areas_a_entrevistar": ["Ventas", "Marketing", "Dirección"],
                "impacto_si_no_se_resuelve": "Pérdida de oportunidades de venta, sin métricas para mejorar el proceso comercial.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CRM", "Excel", "WhatsApp"]
            },
            {
                "proceso": "Gestión documental de proyectos y permisos",
                "descripcion": "Control de planos, permisos municipales, certificados y documentación técnica del proyecto.",
                "señales_de_ausencia": [
                    "Los planos y documentos están en distintas computadoras o servidores",
                    "No siempre sabemos cuál es la versión vigente de un plano",
                    "Los permisos los sigue una persona que es la única que sabe dónde están",
                    "Tuvimos problemas porque trabajamos con planos desactualizados"
                ],
                "preguntas": [
                    "¿Cómo gestionan la documentación técnica (planos, especificaciones) por proyecto?",
                    "¿Tienen un sistema de control de versiones para planos y documentos?",
                    "¿Cómo hacen seguimiento del estado de los permisos y habilitaciones de cada obra?",
                    "¿Quién tiene acceso a qué documentos y cómo se controla?"
                ],
                "areas_a_entrevistar": ["Obra", "Legal", "Dirección técnica"],
                "impacto_si_no_se_resuelve": "Errores de construcción por planos desactualizados, demoras por permisos no gestionados a tiempo, riesgo legal.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["DMS", "SharePoint", "Dropbox", "Carpetas"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # SERVICIOS PROFESIONALES
    # ─────────────────────────────────────────────────────────────────
    "servicios_profesionales": {
        "descripcion": "Estudios contables, jurídicos, consultoras, agencias de publicidad, estudios de diseño, IT services.",
        "tamaño_tipico_arg": "5-50 empleados",
        "sistemas_comunes_arg": ["Excel", "CRM básico", "Sistema de facturación", "Google Workspace", "Notion/Trello"],
        "gaps": [
            {
                "proceso": "Registro de horas y rentabilidad por cliente y proyecto",
                "descripcion": "Si la empresa sabe cuánto tiempo dedica realmente a cada cliente y si eso es rentable.",
                "señales_de_ausencia": [
                    "No registramos las horas trabajadas por cliente",
                    "No sabemos si algunos clientes son más rentables que otros",
                    "El precio lo decidimos por intuición o por lo que cobra la competencia",
                    "Tenemos clientes que consumen mucho tiempo pero pagan poco"
                ],
                "preguntas": [
                    "¿Registran las horas dedicadas a cada cliente o proyecto?",
                    "¿Pueden calcular la rentabilidad real de un cliente después de restar el tiempo dedicado?",
                    "¿Tienen definida una tarifa interna por hora de cada perfil del equipo?",
                    "¿Cómo deciden si renovar o cancelar un contrato con un cliente?"
                ],
                "areas_a_entrevistar": ["Dirección", "Administración", "Líderes de equipo"],
                "impacto_si_no_se_resuelve": "Clientes poco rentables consumiendo capacidad, incapacidad de pricear correctamente, crecimiento de facturación sin crecimiento de rentabilidad.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Time tracking", "ERP", "Excel"]
            },
            {
                "proceso": "Pipeline comercial y gestión de propuestas",
                "descripcion": "Proceso de captación, seguimiento y cierre de nuevos clientes.",
                "señales_de_ausencia": [
                    "Las propuestas las hacemos desde cero cada vez",
                    "No llevamos registro de cuántas propuestas mandamos y cuántas cerramos",
                    "No sabemos de dónde vienen nuestros clientes nuevos",
                    "Los leads los sigue el dueño o socio en su cabeza"
                ],
                "preguntas": [
                    "¿Tienen un proceso documentado para responder a nuevas oportunidades?",
                    "¿Saben cuál es su tasa de conversión de propuesta a cliente?",
                    "¿Tienen templates de propuestas o las escriben desde cero cada vez?",
                    "¿De qué canales vienen la mayoría de sus clientes nuevos?"
                ],
                "areas_a_entrevistar": ["Dirección", "Comercial", "Marketing"],
                "impacto_si_no_se_resuelve": "Crecimiento dependiente del azar, tiempo desperdiciado en propuestas de baja probabilidad, sin métricas para mejorar.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CRM", "Excel", "Google Docs"]
            },
            {
                "proceso": "Gestión del conocimiento y documentación de procesos",
                "descripcion": "Si el conocimiento crítico está documentado o reside solo en personas específicas del equipo.",
                "señales_de_ausencia": [
                    "Si alguien se va de la empresa perdemos el conocimiento",
                    "Los procesos no están documentados en ningún lado",
                    "Cada uno hace las cosas a su manera",
                    "Los nuevos tardan mucho en ser productivos porque aprenden de oído"
                ],
                "preguntas": [
                    "¿Tienen documentados los procesos clave del estudio?",
                    "¿Si una persona clave se fuera mañana, cuánto tardarían en reemplazarla?",
                    "¿Cómo se incorpora un colaborador nuevo? ¿Hay un proceso de onboarding?",
                    "¿Tienen base de conocimiento compartida o cada uno maneja su información?"
                ],
                "areas_a_entrevistar": ["Dirección", "RRHH", "Líderes de equipo"],
                "impacto_si_no_se_resuelve": "Alta dependencia de personas clave, dificultad de escalar, riesgo de pérdida de conocimiento crítico.",
                "urgencia": "Media",
                "cuadrante": "Persona",
                "sistemas_relacionados": ["Wiki", "Notion", "Confluence", "Google Drive"]
            },
            {
                "proceso": "Medición de satisfacción y retención de clientes",
                "descripcion": "Proceso para detectar tempranamente si un cliente está insatisfecho antes de que se vaya.",
                "señales_de_ausencia": [
                    "Nos enteramos que un cliente está insatisfecho cuando cancela",
                    "No hacemos encuestas de satisfacción",
                    "La relación con el cliente la maneja solo el socio a cargo",
                    "No tenemos indicadores de churn o retención"
                ],
                "preguntas": [
                    "¿Cómo detectan si un cliente está insatisfecho con el servicio?",
                    "¿Hacen algún tipo de revisión periódica de la relación con cada cliente?",
                    "¿Saben cuál es su tasa de retención anual?",
                    "¿Qué pasa cuando un cliente se va? ¿Analizan el motivo?"
                ],
                "areas_a_entrevistar": ["Dirección", "Account managers", "Socios"],
                "impacto_si_no_se_resuelve": "Pérdida de clientes evitable, sin aprendizaje de los motivos de churn, base de clientes inestable.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["CRM", "NPS tool", "Excel"]
            }
        ]
    },

    # ─────────────────────────────────────────────────────────────────
    # GAPS TRANSVERSALES (aplican a TODAS las industrias)
    # ─────────────────────────────────────────────────────────────────
    "transversal": {
        "descripcion": "Procesos que deben estar cubiertos en cualquier empresa mediana argentina independientemente de su industria.",
        "gaps": [
            {
                "proceso": "Seguridad de la información y backups",
                "descripcion": "Si la empresa tiene procesos de backup, control de accesos y protección básica de datos.",
                "señales_de_ausencia": [
                    "Nunca hablaron de backups o seguridad en las entrevistas",
                    "No mencionaron política de contraseñas o accesos",
                    "Toda la información está en una sola computadora o servidor sin redundancia"
                ],
                "preguntas": [
                    "¿Con qué frecuencia se hacen backups de los datos críticos y dónde se guardan?",
                    "¿Tienen política de contraseñas y accesos diferenciados por rol?",
                    "¿Alguna vez tuvieron pérdida de datos? ¿Cómo lo resolvieron?",
                    "¿Tienen contrato de soporte técnico para sus sistemas críticos?"
                ],
                "areas_a_entrevistar": ["Sistemas/TI", "Dirección", "Administración"],
                "impacto_si_no_se_resuelve": "Riesgo de pérdida total de datos, vulnerabilidad ante ataques, sin continuidad del negocio ante incidentes.",
                "urgencia": "Alta",
                "cuadrante": "Tecnología",
                "sistemas_relacionados": ["Backup", "Antivirus", "Firewall"]
            },
            {
                "proceso": "Presupuesto y forecast financiero",
                "descripcion": "Si la empresa planifica financieramente y hace seguimiento del presupuesto.",
                "señales_de_ausencia": [
                    "No mencionaron presupuesto ni planificación financiera",
                    "Toman decisiones de inversión sin proyecciones",
                    "No saben cuánto van a facturar el mes que viene"
                ],
                "preguntas": [
                    "¿Tienen presupuesto anual? ¿Lo revisan mensualmente?",
                    "¿Hacen proyecciones de flujo de caja a 3 o 6 meses?",
                    "¿Quién toma las decisiones de inversión y con qué información?",
                    "¿Tienen separados los gastos personales del dueño de los de la empresa?"
                ],
                "areas_a_entrevistar": ["Dirección", "Administración", "Contabilidad"],
                "impacto_si_no_se_resuelve": "Decisiones de inversión sin base, sorpresas de caja, imposibilidad de planificar el crecimiento.",
                "urgencia": "Alta",
                "cuadrante": "Datos",
                "sistemas_relacionados": ["Excel", "ERP", "Sistema contable"]
            },
            {
                "proceso": "Gestión de RRHH: legajos, liquidaciones y ausentismo",
                "descripcion": "Si los procesos de gestión de personal están sistematizados y cumplen la normativa laboral argentina.",
                "señales_de_ausencia": [
                    "No mencionaron cómo gestionan el personal",
                    "El área de RRHH no fue entrevistada",
                    "Mencionaron que liquidan sueldos en Excel o que lo hace el contador externo sin sistema"
                ],
                "preguntas": [
                    "¿Cómo liquidan los sueldos? ¿Tienen sistema o lo tercerizan?",
                    "¿Los legajos de personal están en papel o digitalizados?",
                    "¿Miden el ausentismo y la rotación de personal?",
                    "¿Tienen sistema para el control de presentismo (fichaje)?"
                ],
                "areas_a_entrevistar": ["RRHH", "Administración", "Dirección"],
                "impacto_si_no_se_resuelve": "Riesgo legal laboral, dificultad de escalar el equipo, sin datos para gestionar el capital humano.",
                "urgencia": "Media",
                "cuadrante": "Proceso",
                "sistemas_relacionados": ["Software de liquidación", "Asistencia", "Excel"]
            },
            {
                "proceso": "Comunicación interna y gestión del conocimiento",
                "descripcion": "Cómo fluye la información entre áreas y si el conocimiento está documentado.",
                "señales_de_ausencia": [
                    "Toda la comunicación es por WhatsApp",
                    "Las decisiones importantes no quedan registradas en ningún lado",
                    "Hay silos de información entre áreas",
                    "Nadie sabe exactamente qué hace el otro"
                ],
                "preguntas": [
                    "¿Cómo se comunican internamente? ¿Tienen alguna herramienta formal?",
                    "¿Cómo toman y registran las decisiones importantes?",
                    "¿Tienen reuniones de equipo regulares? ¿Con qué frecuencia?",
                    "¿Dónde guardan los documentos y procedimientos de la empresa?"
                ],
                "areas_a_entrevistar": ["Todas las áreas", "Dirección"],
                "impacto_si_no_se_resuelve": "Errores por información no compartida, dependencias de personas, dificultad de onboarding, duplicación de trabajo.",
                "urgencia": "Media",
                "cuadrante": "Persona",
                "sistemas_relacionados": ["Slack", "Teams", "WhatsApp", "Notion", "Google Workspace"]
            }
        ]
    }
}


def get_gaps_para_industria(industria: str, incluir_transversales: bool = True) -> list[dict]:
    """
    Retorna todos los gaps relevantes para una industria.
    Siempre incluye los gaps transversales a menos que se indique lo contrario.
    
    industria: clave del dict (ej. "distribucion_logistica")
    """
    gaps = []
    
    if industria in GAPS_POR_INDUSTRIA:
        gaps.extend(GAPS_POR_INDUSTRIA[industria]["gaps"])
    
    if incluir_transversales:
        gaps.extend(GAPS_POR_INDUSTRIA["transversal"]["gaps"])
    
    return gaps


def get_info_industria(industria: str) -> dict:
    """Retorna metadata de la industria: descripción, tamaño típico, sistemas comunes."""
    return {
        k: v for k, v in GAPS_POR_INDUSTRIA.get(industria, {}).items()
        if k != "gaps"
    }


def listar_industrias() -> list[str]:
    """Retorna la lista de industrias disponibles (sin 'transversal')."""
    return [k for k in GAPS_POR_INDUSTRIA.keys() if k != "transversal"]


def get_gaps_por_urgencia(industria: str, urgencia: str = "Alta") -> list[dict]:
    """Filtra gaps por nivel de urgencia para una industria."""
    todos = get_gaps_para_industria(industria)
    return [g for g in todos if g["urgencia"] == urgencia]


def get_gaps_por_cuadrante(industria: str, cuadrante: str) -> list[dict]:
    """Filtra gaps por cuadrante (Proceso, Tecnología, Datos, Persona)."""
    todos = get_gaps_para_industria(industria)
    return [g for g in todos if g["cuadrante"] == cuadrante]


# ─── Mapeo de nombres alternativos → clave estándar ───────────────────────────
# Para que el Agente de Gaps pueda interpretar distintas formas de mencionar una industria

ALIASES_INDUSTRIA = {
    # Distribución
    "distribución": "distribucion_logistica",
    "distribucion": "distribucion_logistica",
    "logística": "distribucion_logistica",
    "logistica": "distribucion_logistica",
    "mayorista": "distribucion_logistica",
    "operador logístico": "distribucion_logistica",
    # Manufactura
    "manufactura": "manufactura_industria",
    "industria": "manufactura_industria",
    "fábrica": "manufactura_industria",
    "fabrica": "manufactura_industria",
    "planta": "manufactura_industria",
    "metalmecánica": "manufactura_industria",
    "alimentos": "manufactura_industria",
    # Retail
    "retail": "retail_comercio",
    "comercio": "retail_comercio",
    "tienda": "retail_comercio",
    "local": "retail_comercio",
    "e-commerce": "retail_comercio",
    "ecommerce": "retail_comercio",
    # Financiero
    "fintech": "servicios_financieros_fintech",
    "financiero": "servicios_financieros_fintech",
    "seguros": "servicios_financieros_fintech",
    "crédito": "servicios_financieros_fintech",
    "broker": "servicios_financieros_fintech",
    # Agro
    "agro": "agro_agroindustria",
    "campo": "agro_agroindustria",
    "agroindustria": "agro_agroindustria",
    "acopio": "agro_agroindustria",
    "cooperativa": "agro_agroindustria",
    # Salud
    "salud": "salud_clinicas_farma",
    "clínica": "salud_clinicas_farma",
    "clinica": "salud_clinicas_farma",
    "sanatorio": "salud_clinicas_farma",
    "farmacia": "salud_clinicas_farma",
    "médico": "salud_clinicas_farma",
    # Construcción
    "construcción": "construccion_real_estate",
    "construccion": "construccion_real_estate",
    "inmobiliaria": "construccion_real_estate",
    "desarrolladora": "construccion_real_estate",
    "real estate": "construccion_real_estate",
    # Servicios profesionales
    "consultoría": "servicios_profesionales",
    "consultoria": "servicios_profesionales",
    "estudio": "servicios_profesionales",
    "agencia": "servicios_profesionales",
    "it services": "servicios_profesionales",
    "software": "servicios_profesionales",
}


def resolver_industria(nombre: str) -> str | None:
    """Convierte un nombre libre de industria a la clave estándar del dict."""
    nombre_lower = nombre.lower().strip()
    if nombre_lower in GAPS_POR_INDUSTRIA:
        return nombre_lower
    return ALIASES_INDUSTRIA.get(nombre_lower)


if __name__ == "__main__":
    # Test rápido
    print("Industrias disponibles:", listar_industrias())
    print("\nGaps de alta urgencia para distribución:")
    for g in get_gaps_por_urgencia("distribucion_logistica", "Alta"):
        print(f"  - {g['proceso']} ({g['cuadrante']})")
    print("\nGaps transversales:")
    for g in GAPS_POR_INDUSTRIA["transversal"]["gaps"]:
        print(f"  - {g['proceso']}")
