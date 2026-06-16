# Capacidad: Memoria Persistida Entre Sesiones

Capability: persisted-memory

El agente RECUERDA al usuario entre sesiones a través de un JSON local: perfil (nivel, rol),
restricciones de cocina (equipamiento), sustituciones que funcionaron e incidentes de cocina. Al
arrancar rehidrata el estado como DEFAULTS (la sesión siempre gana); al cerrar destila la sesión a
memoria duradera con upsert idempotente. Tolerante a ficheros corruptos. Idea adoptada de YesChef.

## Requisitos

### Requisito: Rehidratación como defaults (la sesión gana)
El sistema DEBE, al iniciar con memoria, rellenar perfil y equipamiento SOLO si la sesión aún no los
tiene; nunca debe pisar lo que el usuario diga en la sesión actual.
> Cubre: mejora-post-entrega, design

#### Escenario: La memoria precarga lo vacío
- **CUANDO** existe memoria con `nivel_cocina="principiante"` y la sesión nueva no tiene nivel
- **ENTONCES** el estado arranca con `nivel_cocina="principiante"`

#### Escenario: La sesión gana sobre la memoria
- **CUANDO** la memoria dice "principiante" pero el usuario declara "avanzado" en la sesión
- **ENTONCES** el estado conserva "avanzado"

### Requisito: Destilación al cerrar (upsert idempotente)
El sistema DEBE, al cerrar, guardar perfil, equipamiento, sustituciones exitosas (de mercado) e
incidentes (rescates del `cooking_log`), sin duplicar entradas ya presentes (identidad por claves).
> Cubre: mejora-post-entrega

#### Escenario: Una sustitución y un incidente se recuerdan
- **CUANDO** la sesión sustituyó chorizo por panceta y hubo un rescate por ajo quemado
- **ENTONCES** la memoria guardada contiene esa sustitución y ese incidente

### Requisito: Carga tolerante a fallos
El sistema DEBE devolver un esquema vacío válido si el fichero de memoria no existe o está corrupto,
sin lanzar excepción.
> Cubre: robustez

#### Escenario: Fichero corrupto
- **CUANDO** el JSON de memoria está malformado
- **ENTONCES** la carga devuelve el esquema vacío y el arranque no se rompe

### Requisito: Privacidad de la memoria local
El sistema DEBE guardar la memoria solo en local (`data/*.local.json`, en `.gitignore`) y NUNCA
secretos: solo preferencias de cocina (nivel, equipamiento, sustituciones, incidentes).
> Cubre: seguridad

#### Escenario: La memoria no se commitea
- **CUANDO** se guarda la memoria
- **ENTONCES** el fichero cae bajo `data/*.local.json` (ignorado por git) y no contiene claves ni datos sensibles
