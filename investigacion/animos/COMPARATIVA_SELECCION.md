# Mejorar la selección por ánimo: comparativa breve

29-dic-2026. Rama `animos`. No he publicado nada ni he cambiado la interfaz, las notas previstas o la selección actual: todo es un estudio aparte (`investigacion/animos/`).

## Decisión que propongo

| Punto | Propuesta | Grado de seguridad |
|---|---|---|
| Orden | **Adoptar 50 % encaje y 50 % nota** | El efecto sobre el encaje calculado está medido. Que las listas os gusten más no está demostrado. |
| Comedia ligera | **Adoptar la penalización moderada** (S2: cada temática triste resta 1,5, hasta 3; el drama resta 0,75) | Exploratorio, con lista de cambios revisable |
| Sin temáticas | **Dejarlo como está** | La alternativa aporta poco y mete ruido |
| Películas de referencia | **No adoptarlo aún** | Prometedor en un ánimo de tres, con etiquetas puestas por una IA |

Nada de esto está validado por personas. Las reglas de los puntos 1 a 4 se fijaron por escrito antes de ver resultados (`CRITERIOS.md`); lo que añadí después está marcado.

## 1. Orden: encaje y nota prevista

**Normalización.** El encaje (en desviaciones típicas) y la nota (de 0,5 a 5) tienen escalas distintas, y mezclarlos sin más haría que los porcentajes no significaran nada. Convierto cada uno en su **percentil dentro de la lista completa del ánimo**. Así ambos se reparten igual entre 0 y 1, y un 50 % pesa de verdad la mitad.

- **No depende de los filtros.** Se calcula sobre toda la lista, antes de plataformas, duración o vistas. Filtrar quita películas, pero no cambia el orden relativo de las demás.
- **La nota visible no cambia.** El percentil solo sirve para ordenar.
- **Inconveniente:** el percentil ignora distancias, así que dos notas casi iguales pueden separarse algo. Con una escala lineal alternativa coinciden 8,2 de las 10 primeras en 50/50, 8,6 en 65/35 y 9,5 en 80/20.

Media de las diez primeras en los 33 ánimos, perfil «Los dos»:

| | Nota prevista media | Percentil de encaje | Coinciden con el orden actual |
|---|---|---|---|
| Actual | 4,04 | 53 | 10 de 10 |
| **50/50** | **3,90** | **80** | **5,6** |
| 65/35 | 3,80 | 85 | 4,3 |
| 80/20 | 3,72 | 88 | 3,5 |

El primer paso da casi toda la mejora: 27 puntos de encaje a cambio de 0,14 de nota. Pasar a 65/35 suma 5 puntos y cuesta otras 0,10. Que el encaje suba es esperable, porque se ordena por él; lo útil es ver cuánto cuesta.

## 2. Las diez primeras en seis ánimos

Perfil «Los dos», con Filmin, Netflix, Prime Video y Movistar Plus+, y los filtros por defecto: sin vistas por ninguno, sin documentales, sin secuelas con partes pendientes y con al menos un 3 previsto para cada uno. El orden no cambia cuántas quedan disponibles.

### Algo ligero para reír

48 disponibles de 150 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | El apartamento · 4,6 | El apartamento · 4,6 | Loquilandia · 3,9 | Loquilandia · 3,9 |
| 2 | El moderno Sherlock Holmes · 4,3 | Loquilandia · 3,9 | Annie Hall · 3,8 | Annie Hall · 3,8 |
| 3 | Playtime · 4,1 | Annie Hall · 3,8 | El apartamento · 4,6 | El apartamento · 4,6 |
| 4 | Los caballeros de la mesa cuadrada y sus locos seguidores · 4,1 | Sucedió una noche · 4,0 | Cómo perder a un chico en 10 días · 3,7 | El experto · 3,6 |
| 5 | Toni Erdmann · 4,1 | Cómo perder a un chico en 10 días · 3,7 | El experto · 3,6 | Cómo perder a un chico en 10 días · 3,7 |
| 6 | Sucedió una noche · 4,0 | La vida de Brian · 3,9 | Sucedió una noche · 4,0 | El club de las luchadoras · 3,6 |
| 7 | Shrek 2 · 4,0 | El experto · 3,6 | El club de las luchadoras · 3,6 | Se armó la gorda · 3,6 |
| 8 | La vida de Brian · 3,9 | Se armó la gorda · 3,6 | Se armó la gorda · 3,6 | El terror de las chicas · 3,3 |
| 9 | La LEGO película · 3,9 | El club de las luchadoras · 3,6 | La vida de Brian · 3,9 | Sucedió una noche · 4,0 |
| 10 | Las hojas muertas · 3,9 | El moderno Sherlock Holmes · 4,3 | El terror de las chicas · 3,3 | Las vacaciones del señor Hulot · 3,4 |

### Que nos dé un abrazo

45 disponibles de 150 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | La canción del mar · 4,4 | Intocable · 4,3 | Intocable · 4,3 | Intocable · 4,3 |
| 2 | Nicky, la aprendiz de bruja · 4,3 | La canción del mar · 4,4 | La canción del mar · 4,4 | Tomates verdes fritos · 4,0 |
| 3 | Intocable · 4,3 | Tomates verdes fritos · 4,0 | Tomates verdes fritos · 4,0 | La canción del mar · 4,4 |
| 4 | Comer, beber, amar · 4,3 | Tres avellanas para Cenicienta · 4,0 | Tres avellanas para Cenicienta · 4,0 | Un niño grande · 3,5 |
| 5 | Jatuh Cinta Seperti di Film-Film · 4,3 | Jatuh Cinta Seperti di Film-Film · 4,3 | Jatuh Cinta Seperti di Film-Film · 4,3 | Tres avellanas para Cenicienta · 4,0 |
| 6 | Ponyo en el acantilado · 4,2 | Nicky, la aprendiz de bruja · 4,3 | Un niño grande · 3,5 | Definitivamente, quizás · 3,1 |
| 7 | Una historia verdadera · 4,2 | Un amor contra viento y marea · 4,1 | Nicky, la aprendiz de bruja · 4,3 | El hombre tranquilo · 3,6 |
| 8 | Amélie y los secretos de la lluvia · 4,2 | Comer, beber, amar · 4,3 | Un amor contra viento y marea · 4,1 | Jatuh Cinta Seperti di Film-Film · 4,3 |
| 9 | Sing Street · 4,2 | Arrietty y el mundo de los diminutos · 3,9 | El hombre tranquilo · 3,6 | Un amor contra viento y marea · 4,1 |
| 10 | Un amor contra viento y marea · 4,1 | El cartero (y Pablo Neruda) · 3,8 | Arrietty y el mundo de los diminutos · 3,9 | El cartero (y Pablo Neruda) · 3,8 |

### Llorar a gusto

76 disponibles de 150 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | Sonata de otoño · 4,6 | Cómo hacerse millonario antes de que muera la abuela · 4,5 | Cómo hacerse millonario antes de que muera la abuela · 4,5 | Cómo hacerse millonario antes de que muera la abuela · 4,5 |
| 2 | Yi Yi · 4,6 | Still walking · 4,4 | Still walking · 4,4 | The Farewell · 4,0 |
| 3 | Nadie sabe · 4,5 | Nadie sabe · 4,5 | Nuestra hermana pequeña · 4,1 | Still walking · 4,4 |
| 4 | Cuentos de Tokio · 4,5 | Nuestra hermana pequeña · 4,1 | The Farewell · 4,0 | Nuestra hermana pequeña · 4,1 |
| 5 | Cómo hacerse millonario antes de que muera la abuela · 4,5 | Sonata de otoño · 4,6 | Nadie sabe · 4,5 | Nadie sabe · 4,5 |
| 6 | Still walking · 4,4 | The Farewell · 4,0 | Sonata de otoño · 4,6 | Mi vida sin mí · 3,6 |
| 7 | Breve encuentro · 4,3 | Cría cuervos · 4,1 | Cría cuervos · 4,1 | La habitación del hijo · 3,7 |
| 8 | Fanny y Alexander · 4,2 | Memorias de un caracol · 4,1 | La habitación del hijo · 3,7 | Vortex · 3,7 |
| 9 | El clan de hierro · 4,2 | Alabama Monroe · 4,0 | Alabama Monroe · 4,0 | La gata sobre el tejado de zinc · 3,7 |
| 10 | Nuestra hermana pequeña · 4,1 | Tokyo Sonata · 4,1 | Magnolia · 3,9 | Sonata de otoño · 4,6 |

### Con el corazón en un puño

42 disponibles de 150 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | El infierno del odio · 4,4 | Sed de mal · 3,9 | Sed de mal · 3,9 | Plan oculto · 3,3 |
| 2 | El secreto de sus ojos · 4,0 | M, el vampiro de Düsseldorf · 4,0 | Plan oculto · 3,3 | Los tres días del Cóndor · 3,3 |
| 3 | M, el vampiro de Düsseldorf · 4,0 | Con la muerte en los talones · 4,0 | Los espías · 3,4 | Los espías · 3,4 |
| 4 | El silencio de un hombre · 4,0 | El culpable · 3,5 | M, el vampiro de Düsseldorf · 4,0 | La habitación del pánico · 3,1 |
| 5 | Con la muerte en los talones · 4,0 | Los espías · 3,4 | El culpable · 3,5 | El culpable · 3,5 |
| 6 | Sed de mal · 3,9 | Plan oculto · 3,3 | Los tres días del Cóndor · 3,3 | Sed de mal · 3,9 |
| 7 | V de Vendetta · 3,9 | Vivir y morir en Los Ángeles · 3,6 | Con la muerte en los talones · 4,0 | M, el vampiro de Düsseldorf · 4,0 |
| 8 | Retorno al pasado · 3,7 | Los tres días del Cóndor · 3,3 | La habitación del pánico · 3,1 | Con la muerte en los talones · 4,0 |
| 9 | Ascensor para el cadalso · 3,7 | El silencio de un hombre · 4,0 | Vivir y morir en Los Ángeles · 3,6 | Frenesí · 3,3 |
| 10 | Argo · 3,6 | Chacal · 3,5 | Chacal · 3,5 | Déjà Vu · 3,1 |

### Que nos vuele la cabeza

29 disponibles de 110 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | Blade Runner · 4,1 | Solaris · 4,0 | Solaris · 4,0 | Solaris · 4,0 |
| 2 | Hijos de los hombres · 4,1 | Desafío total · 3,7 | Desafío total · 3,7 | El efecto mariposa · 3,2 |
| 3 | Solaris · 4,0 | Blow-Up · 3,4 | Blow-Up · 3,4 | Blow-Up · 3,4 |
| 4 | Los sueños de Akira Kurosawa · 4,0 | Un viaje alucinante al fondo de la mente · 3,3 | Un viaje alucinante al fondo de la mente · 3,3 | Un viaje alucinante al fondo de la mente · 3,3 |
| 5 | El espíritu de la colmena · 3,8 | Plan diabólico · 3,8 | El efecto mariposa · 3,2 | Desafío total · 3,7 |
| 6 | Plan diabólico · 3,8 | El efecto mariposa · 3,2 | A Scanner Darkly (Una mirada en la oscuridad) · 3,3 | eXistenZ · 3,2 |
| 7 | Desafío total · 3,7 | A Scanner Darkly (Una mirada en la oscuridad) · 3,3 | Plan diabólico · 3,8 | A Scanner Darkly (Una mirada en la oscuridad) · 3,3 |
| 8 | La invasión de los ultracuerpos · 3,6 | Los cronocrímenes · 3,3 | eXistenZ · 3,2 | Los cronocrímenes · 3,3 |
| 9 | Al filo del mañana · 3,6 | eXistenZ · 3,2 | Los cronocrímenes · 3,3 | Plan diabólico · 3,8 |
| 10 | Moon · 3,5 | Hijos de los hombres · 4,1 | Videodrome · 3,4 | La fuga de Logan · 3,0 |

### Una comedia romántica

50 disponibles de 150 en la lista.

| | Actual (solo nota) | 50/50 | 65/35 | 80/20 |
|---|---|---|---|---|
| 1 | El apartamento · 4,6 | El bazar de las sorpresas · 4,2 | El bazar de las sorpresas · 4,2 | El bazar de las sorpresas · 4,2 |
| 2 | Las señoritas de Rochefort · 4,4 | Jatuh Cinta Seperti di Film-Film · 4,3 | Jatuh Cinta Seperti di Film-Film · 4,3 | Pretty Woman · 3,7 |
| 3 | Jatuh Cinta Seperti di Film-Film · 4,3 | El apartamento · 4,6 | Pretty Woman · 3,7 | Tienes un e-mail · 3,6 |
| 4 | El bazar de las sorpresas · 4,2 | Pretty Woman · 3,7 | Tienes un e-mail · 3,6 | Mensajes de voz para Isabelle · 3,4 |
| 5 | Un amor contra viento y marea · 4,1 | Kal Ho Naa Ho · 3,8 | Kal Ho Naa Ho · 3,8 | Jatuh Cinta Seperti di Film-Film · 4,3 |
| 6 | Sucedió una noche · 4,0 | Tienes un e-mail · 3,6 | Mensajes de voz para Isabelle · 3,4 | Ardid femenino · 3,5 |
| 7 | El graduado · 4,0 | Desayuno con diamantes · 3,8 | Cómo perder a un chico en 10 días · 3,7 | Notting Hill · 3,6 |
| 8 | La rosa púrpura de El Cairo · 3,9 | Cómo perder a un chico en 10 días · 3,7 | Ardid femenino · 3,5 | Kal Ho Naa Ho · 3,8 |
| 9 | Dos en la carretera · 3,9 | La gran enfermedad del amor · 3,7 | Notting Hill · 3,6 | Cómo perder a un chico en 10 días · 3,7 |
| 10 | Las hojas muertas · 3,9 | Sucedió una noche · 4,0 | Desayuno con diamantes · 3,8 | La gran enfermedad del amor · 3,7 |

**Lectura.**
- *Mejoran:* «Que nos vuele la cabeza» (entran *El efecto mariposa*, *Los cronocrímenes* o *eXistenZ*) y «Una comedia romántica» (*Pretty Woman*, *Tienes un e-mail*).
- *Con el corazón en un puño* se acerca más al thriller puro, pero baja bastante la nota: con 80/20 aparecen varias de 3,1 a 3,3.
- *Llorar a gusto* cambia poco: ya encajaba bien.
- *Pérdidas discutibles:* en «Que nos vuele la cabeza», *Blade Runner* sale de las diez en las tres mezclas.
- *El apartamento* sigue primera en comedia ligera con 50/50. El orden solo no arregla ese caso; lo trata el punto 4.

## 3. Películas sin temáticas

El 30 % de las candidatas (2.249) no tiene temáticas. Son mucho menos conocidas: mediana de 3.900 notas en Letterboxd frente a 64.600. Entre lo que podéis ver ahora son 292 de 2.005, un 15 %, así que en la práctica el problema es menor de lo que sugería el informe anterior.

**Alternativa:** puntuarlas solo con la semántica y admitirlas si igualan a la película mediana de las elegidas con temáticas en ese ánimo.

**Contraste:** oculto las temáticas a películas que sí las tienen y miro cuántas de las admitidas estaban de verdad en la lista. Es una medida indirecta, porque compara con nuestra propia lista y no con vuestro criterio.

| | Entradas en los 33 ánimos | Disponibles | Acierto en el contraste |
|---|---|---|---|
| Actual | 241 | 55 | 97 % |
| Umbral en la mediana | 910 | 151 | 77 % |
| Umbral más exigente, percentil 75 (añadido después) | 360 | 57 | 89 % |

| Ánimo | Disponibles ahora → con la mediana | Acierto en el contraste |
|---|---|---|
| Algo ligero para reír | 48 → 54 | 64 % |
| Que nos dé un abrazo | 45 → 60 | **28 %** |
| Llorar a gusto | 76 → 79 | 91 % |
| Con el corazón en un puño | 42 → 45 | 51 % |
| Que nos vuele la cabeza | 29 → 31 | 74 % |
| Una comedia romántica | 50 → 50 | 91 % |

- **A favor:** entran títulos razonables como *Plácido*, *Milagro en Milán* o *Las vidas de Marona*.
- **En contra:** en «Que nos dé un abrazo» también entran *La prima Angélica* o *Toni*, que no encajan. En comedia ligera entra *Bo Burnham: Inside*, que no es ligera. Con el umbral exigente el ruido baja, pero apenas hay ganancia (57 disponibles frente a 55).

**Conclusión:** no compensa. Los ánimos de tono son justo donde la semántica sola falla más.

## 4. Comedia ligera

| Variante | Dramas en la lista | Disponibles | *El apartamento* (puesto por encaje) | *Toni Erdmann* |
|---|---|---|---|---|
| Actual | 28 de 150 | 48 | 19 | Dentro |
| S1: más castigo a lo triste | 27 | 47 | 19 | Fuera |
| **S2: S1 y drama −0,75** | **7** | **49** | **65** | **Fuera** |
| S3: S1 y drama −1,5 | 1 | 50 | Fuera | Fuera |

- **S1 casi no cambia nada:** solo sale *Toni Erdmann*. *El apartamento* no tiene temáticas tristes que castigar.
- **S3 es casi una prohibición del drama**, lo que querías evitar.
- **S2, lo que sale con razón:** *Toni Erdmann*, *Las hojas muertas*, *Withnail y yo*, *No esperes demasiado del fin del mundo*.
- **S2, comedias válidas que se pierden:** *El diario de Bridget Jones*, *Lío embarazoso*, *Quemar después de leer*, *La muerte de Stalin*, *El circo*, *Spice World*. De ellas, solo *Quemar después de leer* y *La muerte de Stalin* están disponibles ahora para los dos.
- **S2, lo que entra:** *Cantando bajo la lluvia*, *La fiera de mi niña*, *Elf*, *Supersalidos*, *La boda de mi mejor amiga*, *El reportero*, *Chicken Run*.

**S2 con orden 50/50:** Loquilandia, Sucedió una noche, Annie Hall, Cómo perder a un chico en 10 días, La vida de Brian, El experto, **El apartamento (7.ª)**, Se armó la gorda, El club de las luchadoras, El moderno Sherlock Holmes.

*El rey de la comedia* seguiría entrando con cualquier variante si no estuviera vetada. El veto manual sigue haciendo falta.

## 5. Piloto con películas de referencia

Tres ánimos, con los vectores harrier que ya existían. En cada uno etiqueté entre 24 y 27 películas que encajan y otras tantas que no, antes de calcular nada. En 200 repartos al azar, 8 y 8 hacen de referencia y **se evalúa solo con las demás**, quitando las que comparten director con las referencias.

La cifra es la probabilidad de puntuar más alto una que encaja que una que no (0,50 es azar):

| Ánimo | Solo frases | Solo referencias | Sistema actual | Actual + referencias |
|---|---|---|---|---|
| Algo ligero para reír | 0,72 | 0,87 | 0,84 | 0,88 |
| Que nos dé un abrazo | 0,71 | 0,86 | 0,88 | 0,94 |
| Que nos vuele la cabeza | 0,95 | 0,96 | 0,99 | 1,00 |

- **Los ejemplos captan el tono mejor que las frases** en los dos ánimos de tono. Al sumarlos al sistema actual la mejora es más pequeña, porque las temáticas ya hacían parte del trabajo.
- **Puede ser en parte un espejismo.** En «Que nos dé un abrazo» entran sobre todo películas infantiles de animación (*Toy Story 4*, *Buscando a Nemo*, *Campanilla*): puede estar aprendiendo «infantil» y no «reconfortante». En comedia ligera saldría *Playtime*.
- Las etiquetas son mías, de una IA, y hay ejemplos fáciles, sobre todo en el tercer ánimo.

**Conclusión:** exploratorio. Si se retoma, probaría solo «Que nos dé un abrazo», con ejemplos elegidos por vosotros.

## 6. Qué está demostrado y qué no

- **Comprobado por cálculo:** el orden no depende de los filtros por construcción, las notas no cambian y las cifras de nota, encaje y disponibilidad son las reales de hoy.
- **Exploratorio:** que 50/50 os guste más, que S2 sea mejor comedia ligera, los aciertos del contraste sin temáticas y todo el piloto.
- **No estudiado:** los perfiles individuales en detalle y otros pesos.

Reproducir: `python3 -I investigacion/animos/estudio.py`.
