#Regreso a la pantalla de capítulos:
label volver_a_capitulos:

    "Volviendo a la lista de capítulos..."

    return

# Capítulo 1 ----> Tutorial
label fase_tutorial:
    # --- Diálogo de prueba del nombre de Perfil -------------------------
    # El !q escapa los corchetes y llaves por si algún día el Perfil admitiera
    # esos caracteres: sin él, un nombre con "[" se comería lo que viniera
    # detrás, porque es lo que Ren'Py usa para interpolar.
    "Hola, [jugador!q]. ¡Bienvenido a mi TFG!"
    "Ese nombre no es el de tu cuenta: es el que has puesto en tu Perfil."
    "Cámbialo ahí, vuelve a entrar a jugar, y esta línea te llamará de otra forma."
    # --- Fin del diálogo de prueba --------------------------------------

    "¿Esta es tu primera vez jugando a una Visual Novel?"

    # Otro "call" por lo mismo: cuando el jugador conteste, la ejecución
    # vuelve justo aquí debajo.
    call pregunta_tutorial

    return

label iniciar_tutorial:

    "Una Visual Novel es un juego de historia interactiva, donde tú eliges qué camino seguir."
    "Cada vez que hagas clic en la pantalla, el diálogo que tienes aquí debajo irá cambiando a otro nuevo."
    
    "Solo podrás avanzar en la historia si tienes PAs (Puntos de Acción) en tu cuenta, así que si te quedas sin ellos no podrás continuar."
    "Los PA se obtienen iniciando sesión por primera vez cada día, o comprando en la tienda (aunque la tienda ahora mismo no es funcional :p)"
    "De todas formas, como la idea es que se pueda jugar y probar el juego en sus distintos estados, temporalmente se pueden modificar los PA de cada cuenta haciendo clic encima e introduciendo el número que nos interese."
    "De esta manera no tendrás que esperar 24h a tener más PAs y podrás comprobar qué mensaje sale si los pones a 0."
    
    "A veces verás eventos donde deberás seleccionar una respuesta de entre varias."
    "¡Atento a eso! Ahí es donde tu historia empezará a cambiar. Pues, dependiendo de qué respondas, desencadenarás distintos eventos y reacciones."
    "Lo bueno es que si no te gusta la dirección que has tomado con tus decisiones, ¡puedes rehacer el capítulo desde cero!"
    "Eso borrará tus datos de guardado, pero podrás cambiar el juego y tomar otra senda."
    "Otra opción que te puede interesar es la de releer el capítulo."
    "Te permitirá jugarlo entero sin gastar PAs y podrás ver qué pasaba al seleccionar las otras respuestas, ¡y lo mejor es que no sobrescribirá tu partida principal!"

    "¡Con esto ya tienes la información suficiente para empezar a jugar!"
    "¿Te ha quedado alguna duda? ¿Quieres que lo vuelva a explicar todo?"

    menu:
        "No, gracias. Con esto voy bien (INICIAR HISTORIA)":
            "¡Perfecto! Pues entonces... ¡A disfrutar de la historia! <3"
            $ tutorial = False

        "Sí, por favor. Quiero que me lo expliques otra vez (REINICIAR TUTORIAL)":
            "¡Claro! No hay problema. ¡Vamos a ello!"
            # Vuelve al principio de esta misma etiqueta. El "call" que trajo
            # hasta aquí sigue en pie, así que el "return" de abajo seguirá
            # devolviendo al sitio correcto cuando por fin se salga.
            jump iniciar_tutorial

    return

# Pregunta si hace falta tutorial. Se llama con "call", así que termina con
# "return" para devolver el control a quien la llamó: fase_tutorial, que sigue
# justo por donde se quedó.
#
# Las dos ramas del menú acaban en el mismo sitio, ese "return" del final: la
# de abajo directamente, y la de arriba después de contar el tutorial entero.
label pregunta_tutorial:

    menu:
        "Sí, no tengo ni idea de qué voy a encontrarme (INICIAR TUTORIAL)":
            "No pasa nada. ¡Ahora mismo te explico de qué va todo!"
            $ tutorial = True
            # Otro "call": el tutorial se cuenta entero y, cuando termina, la
            # ejecución vuelve aquí, al final de esta rama del menú.
            call iniciar_tutorial

        "No, ya he probado otros antes (SALTAR TUTORIAL)":
            $ tutorial = False
            "¡Entendido! Pues entonces... ¡A disfrutar de la historia! <3"

    return

# Capítulo 1 ---> Historia
label le_pregunta:
    # Al cochero no le gusta que le den conversación.
    $ aprecio("cochero", -5, "cochero_pregunta")
    j "D-Disculpe..."
    show cochero 
    c "..."
    j "P-Perdone que le moleste pero... ¿Sabría decirme cuánto falta para llegar?"
    c "Hmph..."
    j "..."
    c "..."
    j "{i} Vaya, creo que se ha molestado... Quizás no debí preguntarle nada.{/i}"
    hide cochero
    return

label no_le_pregunta:
    j "{i} No, creo que es mejor no hable. Quizás se lo acabe tomando a mal y se piense que le estoy metiendo prisas. {/i}"
    j "{i} Además, viendo lo callado que es, quizás ni me responda... En fin, tendré que esperar y rezar para que no tardemos mucho. {/i}"
    return

# Preguntas a Glen que el jugador ya ha hecho. La pantalla 'choice' (ver
# screens.rpy) pinta en gris las opciones con un 'pregunta=' que esté aquí.
default preguntas_glen_hechas = set()

label preguntas_a_Glen:
    menu:
        "¿Qué es la magia exactamente?" (pregunta="magia"):

            $ preguntas_glen_hechas.add("magia")
            call que_es_la_magia

        "¿Cómo surgió en este mundo?" (pregunta="origen"):

            $ preguntas_glen_hechas.add("origen")
            call como_surgio_la_magia

        "¿Qué opinión general tiene la gente de los magos?" (pregunta="opinion"):

            $ preguntas_glen_hechas.add("opinion")
            call opinion_general_magos

        "¿Qué puedes enseñarme?" (pregunta="enseñar"):

            $ preguntas_glen_hechas.add("enseñar")
            call que_puedes_enseñarme

        "¿Cuál es mi trabajo en esta tienda?" (pregunta="trabajo"):

            $ preguntas_glen_hechas.add("trabajo")
            call trabajo_en_tienda

        "Realmente no quiero preguntarte nada.":

            call no_tengo_preguntas
        
    return

label que_es_la_magia:
    g "La magia es el control de la energía que existe en este mundo."
    g "Todo, desde los seres vivos hasta los objetos, tienen un mínimo de energía que es imperceptible para casi todo el mundo menos para los que son como nosotros."
    g "Gracias a nuestro don, podemos manipular esa energía de multiples formas. Podemos estabilizarla, alterarla para que se transforme en otra cosa, invocarla..."
    j "¿T-Tantas cosas se pueden hacer?"
    g "Sé que parece sorprendente, pero así es. Ahora mismo tú eres una aprendiza, asi que es lógico que apenas sepas hacer nada. Pero conmigo aprenderás a hacer más cosas de las que imaginas."
    g "Al fin y al cabo, el tope es el que indique tu conocimiento y tu imaginación. Ya que te sobra de lo segundo, deja que te ayude con lo primero."
    call preguntas_a_Glen
    return

label como_surgio_la_magia:
    g "¿Cómo surgió, dices?"
    g "Pues... Fue hace siglos, la verdad. Mucho antes de que tú y no naciésemos."
    g "Por lo que dicen las antiguas escrituras, nuestro mundo era igual a como es ahora, solo que sin magia. Un día, la luz se fue volviendo violeta poco a poco, y los que miraron al cielo vieron una estrella de ese color brillando en el cielo."
    g "A ese evento se lo conoce como *El Destello*. Nadie sabe qué lo provocó, pero todos los estudios coinciden en lo mismo: la magia surgió a raíz de él."
    j "¿En serio? ¿D-De verdad antes no existía?"
    g "Eso parece... Hay pinturas, obras literarias y manuscritos de épocas anteriores al destello que demuestran que la magia era algo que consideraban imposible o relacionado con la fantasía."
    g "Hay quienes teorizan con que El Destello trajo la magia y la esencia de las cosas, y otros que dicen que simplemente desbloqueó la habilidad innata en algunas personas para ver y controlar algo que siempre estuvo ahí."
    g "Sea como sea, es evidente que El Destello lo cambió  todo. Por eso también contamos los años a partir de ese evento."
    call preguntas_a_Glen
    return

label opinion_general_magos:
    g "Hmmm... Esa pregunta es complicada de responder."
    j "¿Por qué, tío Glen?"
    g "Cualquiera creería que a estas alturas, el mundo se habría acostumbrado a la magia, pero lamentablemente no es el caso."
    g "La naturaleza humana es compleja, y las personas solemos desconfiar de aquello que no conocemos y que nos resulta amenazante."
    g "Y lamentablemente no todos los magos tienen buenas intenciones. Muchos han manchado nuestra fama, haciendo que aquellos que no poseen nuestro don nos admiren pero que también nos teman."
    g "Por suerte, no todos son así. Hay lugares donde los ciudadanos están más acostumbrados a nuestra presencia, a contar con nuestra ayuda y protección, y a no meter a todos los magos en un mismo saco... Y Celnaria parece que va camino de convertirse en uno de esos sitios."
    j "Ah... E-Es que..."
    "[jugador!q] dudó si hablarle o no del cochero, pero no hizo falta. Glen parecía saber por dónde iban sus pensamientos."
    g "Obviamente que una ciudad sea más afín a los magos, no significa que todos los que vivan aquí lo sean. Lamentablemente te encontrarás a personas por aquí a las que les dará igual la postura de la mayoría: no nos tragarán por el hecho de ser magos."
    j "¿Y eso nos pondrá en peligro? ¿P-Pueden atacarnos o algo?"
    g "A ver, esa posibilidad nunca es nula, [jugador!q]. Da igual lo seguro que sea un lugar: siempre somos susceptibles a que se nos ataque."
    g "Pero lo bueno es que nosotros no somos ciudadanos indefensos. Tenemos nuestro poder, y podemos usarlo para crear barreras protectoras y otro tipo de hechizos que eviten que nos lastimen. Pero ya hablaremos de eso en otro momento."
    call preguntas_a_Glen
    return

label que_puedes_enseñarme:
    g "¡Me alegra que lo preguntes! La respuesta es sencilla: todo lo que sé."
    g "Por lo pronto quiero que te acostumbres a detectar la energía de los objetos que te rodean. Que puedas moverlos sin tocarlos, repararlos cuando se rompan, o incluso encontrar a su legítimo dueño en caso de que no te pertenezcan y quieras devolverlos."
    g "Eso es útil, y además te hace sumar puntos con los ciudadanos, pues habrá muchos que agradezcan que les devuelvas sus joyas o sus bolsas con monedas de oro."
    g "Sin embargo, para este negocio necesitas tener conocimientos especiales sobre elaboración de ungüentos, pociones, elixires..."
    j "Vaya..."
    g "Y no solo necesitarás seguir una receta o saberte los nombres de las plantas de memoria, sino que tendrás que usar también tus poderes para alargar sus efectos o potenciarlos."
    g "Por supuesto hay otras muchas cosas que sé y que son bastante complejas, pero por ahora quiero que nos centremos en esto, y quizás en un hechizo de protección básico."
    g "Sé que suena intimidante, pero no te preocupes. Noto el poder que mana de ti, [jugador!q]. Sé que serás capaz de hacerlo. Solo es cuestión de tiempo, paciencia y práctica."
    call preguntas_a_Glen
    return

label trabajo_en_tienda:
    g "Bueno, este local se llama *Lavanda y Salvia*, y es una botica. Por tanto, tu trabajo pasará por inventar nuestros ingredientes y productos, atender a los clientes y venderles aquello que necesiten."
    g "También tendrás que aprender a fabricar pociones y elixires, ungüentos... Y muchas veces solo tendrás que escuchar sus problemas y aconsejarlos."
    j "¿En serio? ¿Eso también tenemos que hacerlo?"
    g "¡Claro que sí! A veces vienen a la tienda creyendo que necesitan un remedio mágico, cuando solo necesitan una taza de té y que alguien los escuche."
    g "La vida a veces es demasiado complicada, incluso para los nobles. Si ven que en vez de aprovecharte de sus riquezas intentas ayudarlos de corazón, no solo te habrás ganado un cliente, sino un aliado o incluso un amigo."
    g "Otras veces, en cambio, ocurre lo contrario. Puede venir gente a curiosear sin saber qué dolencia tienen, y será trabajo nuestro recetarle lo que necesiten y convencerle de que se lo lleven."
    g "Es un trabajo que requiere ojo clínico, paciencia y don de gentes, pero eso se puede ir aprendiendo con el tiempo."
    call preguntas_a_Glen
    return

label no_tengo_preguntas:
    g "Fantástico entonces."
    return

label estupenda:
    $ aprecio("tio_glen", 5, "glen_cuarto")
    j "¡Es una preciosidad! Nunca he tenido tanto espacio para mí sola... ¡Me encanta, tio Glen! Muchas gracias."
    g "Me alegra que te guste. Sé que no es una habitación a parte como tal, pero he intentado darte tu espacio y tu privacidad."
    return

label bien:
    $ aprecio("tio_glen", -5, "glen_cuarto")
    j "Es bonita, aunque..."
    g "Aunque... ¿qué?"
    "[jugador!q] sonrió algo incómoda, dudando sobre qué decir."
    j "Creía que serían dos habitaciones separadas... Me preocupa que no hay mucha privacidad."
    g "Y-Ya... A ver, he puesto estos biombos para intentar crear ese efecto, pero... Lo siento, no puedo hacer mucho más."
    g "De todas formas, no te preocupes. No me queda mucho para jubilarme y mudarme a otro sitio, por lo que esto va a ser temporal. Cuando te des cuenta, todo este cuarto será tuyo."
    return

label no_te_preocupes:
    # A Oliver no le convence que le den la razón en todo...
    $ aprecio("oliver", -5, "oliver_disculpa")
    j "Entiendo que mi tío y tú tenéis posturas diferentes, y que yo he llegado en un momento en el que quizás esto era lo que menos necesitabas."
    j "Si te sirve de algo, yo tampoco quería tener a nadie vigilándome... Entiendo que así Glen se siente mejor, pero odio causaros problemas."
    o "..."
    o "Ya... En fin..."
    return

label mira_si:
    # ...y sí que le planten cara.
    $ aprecio("oliver", 5, "oliver_disculpa")
    j "Has sido un borde, me has empujado con malas formas, y yo no sabía nada sobre lo que había dicho el tío Glen... y aun así, la has pagado conmigo como si todo fuese culpa mía."
    o "!!!"
    o "O-Oye, eso..."
    j "Pero no te preocupes, acepto tus disculpas. Un mal día lo tenemos todos."
