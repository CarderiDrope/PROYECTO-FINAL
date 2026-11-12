
label capi_1:
    # La carta de Glen la lleva encima desde antes de que empiece la historia.
    $ descubrir("carta_glen")
    # Y su hatillo con la ropa. Sale en el inventario desde el principio.
    $ coger("hatillo")
    scene bg paisaje_ext1
    play music camino volume vol_camino fadein 2.0
    $ descubrir("campos_celnaria")
    "{i}Campos de Celnaria, 3647 después del Destello{/i}"

    "El cielo aun tenía tintes rosados cuando el carro apareció al otro lado de la colina."
    "No era un coche de caballos lujoso, ni mucho menos: era una simple carreta tirada por dos caballos y un cochero con malas pulgas."
    
    show cochero 
    $ descubrir("cochero")

    "[jugador!q] no sabía cómo se llamaba, solo que su tío Glen le había pedido el favor de que fuera a recogerla junto con sus pertenencias personales."
    j '{i}"Menos mal que no viajo con muchas cosas, o quizás el cochero estaría incluso de peor humor..."{/i}'
    "El hombre era serio y de caracter seco. Lo único que le había hecho al verla era preguntarle si era la chica a la que debía llevar a Celnaria, y cuando ella le dijo que sí se limitó a gruñir por lo bajo mientras la ayudaba a subir al carro."
    "También la ayudó con sus dos bolsas: en una llevaba su mejor vestido y sus zapatos nuevos, además de un poco de dinero, y en la otra un poco de comida para el viaje."
    "[jugador!q] le había ofrecido una manzana, pero el cochero la había ignorado por completo y había continuado cruzando los senderos pedregosos en silencio."

    hide cochero
    
    "[jugador!q] no sabía qué le pasaba a ese hombre, pero sospechaba que no le hacía gracia escoltar a alguien como... bueno, como ella."
    "Daba igual cuánto se esforzase: siempre habría gente que murmuraría por lo bajo cuando [jugador!q] pasara por el lado, juzgándola y susurrando siempre la misma palabra:"

    "{b}Bruja.{/b}"

    "Siendo sinceros, sí: [jugador!q] era una hechicera. Lo había sido desde su nacimiento, igual que su madre e igual que su tío, Y era precisamente ese parecido familiar el que había propiciado que ella abandonase su hogar."
    "Resulta que Glen, quien no tenía hijos, quería legarle el pequeño negocio que regentaba y enseñarle de paso a usar sus poderes."
    "Después de todo, los iba a necesitar si quería ser una sanadora; Hacer tónicos para curar enfermedades estaba muy bien, pero a veces sería necesario algo más que juntar un poco de hierbas cocidas."
    "[jugador!q] sabía que la casita no era muy grande y que no se ganaba demasiado dinero en ese negocio, pero era útil tanto para los habitantes de Celnaria como para la propia [jugador!q], y eso era algo básico."
    "Después de todo... ¿quién querría casarse con alguien como ella?"
    "Probablemente acabase soltera, como su madre, y entonces ¿quién la cuidaría? ¿Quién velaría por su seguridad cuando viajase por los caminos o cuando se metiera en la cama por las noches, sin más compañía que una vela y su sombra?"
    "Nadie, evidentemente. Nadie... salvo ella misma."
    "No, definitivamente [jugador!q] quería aprender a usar sus poderes. Los necesitaría para sobrevivir y para ganarse la vida, y además le permitirían hacer cosas útiles tanto para los demás como para sí misma."
    "Su madre no lo aprobaba, lamentablemente. Ella opinaba que la magia solo traía problemas y que se podía sobrevivir perfectamente sin usar los poderes, pero [jugador!q] discrepaba. Por eso, cuando Glen le hizo esa oferta, no dudó en aceptarla."
    "Pero claro, una cosa es lo que [jugador!q] deseara hacer con su don, y otra lo que la gente pensase de ella por el mero hecho de poseerlo... Lo que nos devolvía al silencioso cochero que la llevaba hacia el hogar de su tío."

    j "..."
    j '{i} "Me pregunto cuánto quedará para llegar... Empiezo a estar cansada de estar aquí sentada." {/i}'
    j '{i} "Me da cosa preguntarle, pero... ¿Qué hago? ¿Lo intento?"'

    menu:
        "Preguntarle cuánto falta":
            call le_pregunta

        "Permanecer en silencio":
            call no_le_pregunta

    
    scene bg paisaje_ext2
    $ descubrir("celnaria")
    "El viaje continuó sin mayores contratiempos, hasta que de pronto subieron por otra colina... y entonces [jugador!q] lo vio."
    j "Celnaria..."
    "Una sonrisa se dibujó en sus labios. El campo por el que pasaban era hermoso y hoy hacía un día despejado y agradable, pero la visión de las casas lejanas la emocionó incluso más que la propia vegetación."
    "Celnaria era una de las pocas ciudades del reino. Era muy pequeña, apenas un conjunto de cuatro o cinco aldeas juntas, aunque de unos años para acá se había modernizado. Había más negocios, casas mejores, y locales de ocio."
    "Semejante mezcla había atraído a los nobles y a la alta burguesía de la zona, convirtiendo Celnaria en la novedad del momento: un lugar donde la gente apoderada iba de visita de vez en cuando, para alejarse de sus hogares habituales, disfrutar del buen clima o a hacer negocios."
    "Y [jugador!q] iba a vivir allí... Aun no podía creérselo."

    scene bg ciudad
    $ descubrir("barrio_principal")
    play music ciudad volume vol_ciudad fadein 2.0
    "Tardaron otros quince minutos en llegar a la entrada de la ciudad. Los guardias que custodiaban las murallas detuvieron la carreta, y al comprobar que [jugador!q] contaba con el permiso especial para entrar, los dejaron pasar sin mayor complicación."
    "Celnaria era preciosa. Un conjunto de casas de piedra desperdigadas sobre cuestas imposibles, pero rodeada en la lejanía de hermosos bosques y montañas que se veían cubiertos por la niebla mañanera."
    "Flores de vibrantes colores decoraban las ventanas de las viviendas, y sus calles estaban repletas de voces alegres y música."
    "Era mil veces mejor de lo que se esperaba, mil veces más bonita y más grande que la aldeucha donde había crecido toda su vida."

    "La carreta la llevó hasta unos soportales de piedra, deteniéndose delante de un local pequeño con el escaparate más bonito que [jugador!q] había visto en su vida."
    "Estaba decorado por un montón de frascos y flores de llamativos colores, además de algunos libros con ilustraciones botánicas."
    "La puerta se abrió a los pocos segundos, y un hombre alto, delgaducho y sonriente salió para recibirla. Uno que tenía su mismo color de ojos."

    show tioGlen
    $ descubrir("tio_glen")
    g "¡Pero bueno! ¡Si ya estás aquí!"
    j "¡Tío Glen!"
    hide tioGlen

    "El cochero se levantó y sacó las pertenencias de la chica. Después la ayudó a bajar, observando el reencuentro."
    show tioGlen
    g "[jugador!q], ¡cuánto has crecido! No te veía desde que medías menos que una barra de pan. ¿Has tenido un buen viaje?"
    j "Sí, ha sido muy rápido y muy tranquilo."
    g "Ah, estupendo. ¡Me alegro mucho! ¿Esas son todas tus cosas?"

    "Glen se acercó hacia la bolsa para cogerla y colgársela al hombro. También pagó al cochero, dándole las gracias y permitiendo que por fin se fuera."
    
    g "Esperaba más cosas de una chica de tu edad..."
    j "N-No tengo mucho más, la verdad. Y tampoco sabía de cuánto espacio disponía."
    g "Bueno, no pasa nada. ¡Ya te comprarás algunas cosas aquí! Vas a ver que hay muchas tiendas a buenos precios. Vamos, pasa al interior."
    hide tioGlen
    scene bg tienda_interior
    $ descubrir("la_botica")
    "Glen la llevó al interior del hermoso local, iluminado por algunas lámparas y velas por aquí y por allí. Había enormes estanterías repletas de libros, frascos de hierbas y mezclas especiales que probablemente Glen había fabricado él mismo."
    "También había algunos asientos, un mostrador, y unos separadores que dividían la parte frontal del local con la que seguramente se destinaba como trastienda."
    show tioGlen
    g "¿Qué te parece? Bonito, ¿verdad?"
    j "Sí... Es más grande de lo que imaginaba. ¡Y es precioso por dentro! ¿D-De verdad trabajamos aquí?"
    g "¡Claro que sí! Y no solo trabajamos, sino que también vivimos. ¿Ves esas escaleras de ahí? Conducen a la planta superior, y ahí es donde están los dormitorios. Lo he dispuesto todo para que tengas el tuyo propio y algo de privacidad."
    j "¡¿D-De verdad?! Nunca he tenido mi propia habitación..."

    "Glen se rio al ver su reacción y asintió con la cabeza. Sus ojos brillaron con algo parecido a la nostalgia y suspiró."

    g "Te pareces mucho a tu madre, ¿lo sabías? Aunque a ella nunca le ha interesado este mundillo."
    j "Ya... No entiendo el por qué. Creo que este sitio le encantaría."
    g "Bueno... Ya la conoces. No acepta nuestro don, y si pudiera se lo arrancaría de las entrañas... Una lástima. Siempre he creído que tiene un gran potencial."
    g "¡Pero bueno! Ahora lo que importa es que tú estás aquí y podré compartir contigo todo mi saber. Lo que nos lleva a la pregunta más importante. ¿Qué sabes de la magia?"
    j "P-pues... Bueno, no mucho, no."
    j "Mamá nunca me ha contado gran cosa."
    g "Umh... Bueno, quizás sea mejor que te aclare las dudas que tengas ahora. Toma asiento, ¿vale? Voy a por un poco de agua, que imagino que estarás sedienta, y ahora hablamos del tema."

    call preguntas_a_Glen

    "Glen le sonrió y se ajustó la bolsa de pertenencias de [jugador!q] un poco mejor."
    g "Vamos, sube conmigo. Voy a enseñarte tu habitación."

    scene bg dormitorio
    $ descubrir("el_dormitorio")
    "[jugador!q] subió las escaleras tras Glen, y al llevar vio una habitación amplia con una enorme cama a un lado de la habitación. En mitad del cuarto, separado por un grupo de biombos, había una cama más pequeña pero de aspecto muy cómodo."
    
    show tioGlen
    g "¡Bueno! ¡Bienvenida oficialmente a tu cuarto!"
    g "¿Te gusta?"

    menu:
        "¡Es estupenda!":
            call estupenda

        "Está... bien":
            call bien
    
    g "¡Oh, por cierto! Se me olvidaba. Toma esto."

    "Glen se metió la mano en su túnica y le tendió una llave de hierro pequeña."
    $ coger("llave_arcon")

    g "Esto es para ti. Es para que guardes tus cosas en ese arcón de ahí."
    g "Bueno, te dejo que te pongas cómoda, ¿vale? Te veo abajo."
    hide tioGlen
    "[jugador!q] despidió con la mano a Glen, viendo cómo se marchaba y cerraba la puerta tras ella."
    "Al quedarse sola, [jugador!q] se quedó en su zona, de pie, mirando a todas partes embelesada."
    "En el fondo daba igual si el cuarto era grande o no... Era suyo. Ese trocito de habitación era suya."
    "Y ese lugar iba a ser su nuevo hogar..."
    "[jugador!q] guardó lo poco que llevaba en su bolsa dentro del arcón, suspirando aliviada."
    $ gastar("hatillo")

    stop music 
    "En la planta de abajo, de repente, sonó unos golpes secos."
    j "¿Hmm?"
    "[jugador!q] miró hacia su puerta, esperando a ver si esos golpes terminaban... Pero de nuevo volvieron a sonar."
    j "Qué raro... ¿Habrá alguien llamando abajo?"

    scene bg tienda_interior
    "Sin dudar, [jugador!q] salió del dormitorio, bajó las escaleras y se dirigió hacia la entrada de la botica."
    "Allí, los golpes eran más fuertes e insistentes."
    show compi
    $ descubrir("oliver")
    play music tension volume vol_tension fadein 2.0
    "Abrió la puerta, sin saber a quién esperar al otro lado. ¿A un cliente quizás?"

    i "¿Eh?"
    j "!!!"

    "En la entrada había un chico muy alto y atractivo, de pelo oscuro y mirada intensa."
    "¿Quién sería ese chico? ¿Sería alguien importante...?"
    "FIN DEL EPISODIO 1"
    return

label capi_2:
    scene bg tienda_interior 
    play music tension volume vol_tension fadein 2.0
    "Los golpes de la puerta cesaron en cuanto [jugador!q] la abrió, encontrándose de frente con un chico muy atractivo y de aspecto serio."
    show compi
    "El ceño del desconocido se frunció al ver a [jugador!q], como si su presencia le molestase."

    j "H-Hola... ¿En qué...?"
    i "Tiene que ser una broma. ¡¡GLEN!!"

    "El chico pasó al interior casi empujándola, buscando a Glen en el interior de la tienda."
    "[jugador!q] se quedó en shock, pero al ver que el intruso entraba sin miramientos dijo:"

    j "¡O-Oye! No puedes pasar ahí sin permiso."
    i "¿Ah, no? Intenta detenerme. ¡¡GLEN!!"
    with hpunch
    hide compi

    "Ante semejantes gritos, Glen acabó reapareciendo desde el fondo del local. En su mano tenía un frasco burbujeante de color dorado, y alarmado dijo:"
    show compi at left
    show tioGlen at right
    with move
    g "¿Qué es este caos?"
    j "Lo siento mucho, tío Glen, p-pero este chico ha entrado sin permiso..."
    g "¿Chico? Oh..."
    "Sus ojos se posaron en el joven enfadado, que miraba a Glen con las manos echando chispas ropas por los dedos."
    g "¡Hola, Oliver! Buenos días. No te esperaba hasta dentro de unas horas... Veo que ya has conocido a mi sobrina, [jugador!q]"
    o "¿Buenos días? ¡¿En serio?! ¿Me quieres explicar qué demonios hace ELLA aquí?"
    "Glen suspiró con cansancio y miró a Oliver con cara de pocos amigos."
    "[jugador!q], que no entendía nada, se los quedó mirando en silencio."
    g "¿En serio tengo que repetir de nuevo lo obvio? Ya te lo dije el otro día, Oliver. Ya te dije que iba a traer a mi sobrina."
    g "Y ahora, deja de ser un maleducado y preséntate en condiciones."
    j ". . ."
    o ". . ."
    g "Hmph... Vale, si no lo haces tú, lo haré yo."
    g "[jugador!q], este es Oliver. Es mi ayudante en la botica, y a partir de ahora también te asistirá a ti."
    g "Se ocupará de echarte una mano cuando las cosas se te compliquen, y además velará por tu seguridad en esta ciudad."
    # Glen ya lo ha llamado por su nombre y ha explicado para qué lo quiere:
    # las fichas de los dos se completan aquí.
    $ descubrir("glen_tiene_ayudante")
    $ descubrir("oliver_presentado")
    j "Oh..."
    j '{i}"¿En serio? Pero... No parece muy contento de estar aquí..."{/i}'
    "[jugador!q] miró al chico esperando a que dijera algo, pero parecía que Oliver no estaba muy por la labor. Quizás porque no quería decir nada de lo que se arrepintiese."
    "No obstante, Oliver no fue capaz de mantenerse callado mucho más y dijo:"
    o "Bueno, esa es tu versión de los hechos. La mía es diferente."
    "La mirada que le lanzó Glen al chico fue tan fría, que hasta [jugador!q] se estremeció."
    "Sintiendo que ella estaba en una guerra cruzada, [jugador!q] dijo:"
    j "L-Lo siento... Creo que voy a subir arriba un momento, a guardar mis cosas..."
    
    hide tioGlen
    hide compi
    stop music
    scene bg dormitorio
    play music ciudad volume vol_ciudad fadein 2.0
    "Glen intentó detenerla, pero [jugador!q] se marchó rápidamente sin ocultar la incomodidad que sentía."
    "Era evidente que Glen quería ponerle una niñera, y que Oliver no quería cumplir con ese papel."
    "O puede que las cosas fuesen incluso más complejas..."
    
    j"{i}Creo que no se ha alegrado de verme directamente. ¿Será que no solo no quiere hacer de canguro, sino que tampoco quiere que yo esté por la botica...? ¿Temerá que le estorbe...?{/i}"

    "Las voces que sonaban abajo no eran excesivamente elevadas, pero sí lo justo como para que quedase patente que estaban discutiendo."
    "Al cabo de un rato, se silenciaron y otro sonido las sustituyó: unos pasos que subían las escaleras."
    show compi
    
    "Los golpes en la puerta la sobresaltaron. [jugador!q] se levantó de la cama, para abrirla... y se quedó de piedra. Oliver estaba al otro lado."
    "El chico, con cara de circunstancias y bastante incómodo, desvió la vista del rostro de [jugador!q] y dijo:"

    o "Escucha, yo..."
    o ". . ."
    o ". . ."
    j ". . ."
    o "Hmhh..."
    o "Lo siento, ¿vale? He... he sido un maleducado. He debido causarte una impresión horrible."
    
    menu:
        "No te preocupes.":
            call no_te_preocupes

        "Pues mira, sí...":
            call mira_si

    "Un silencio denso se instaló entre ambos tras ese breve intercambio verbal."
    "Durante un momento ninguno de los dos dijo nada más, hasta que Oliver suspiró y se movió visiblemente incómodo."
    o "Glen quiere que te enseñe la zona. Que veas un poco el barrio mientras él lo prepara todo para tu primera clase."
    o "¿Tienes que coger algo o nos vamos ya?"
    j "!!!"
    j "No, no. ¡No te preocupes! Lo tengo todo. Podemos irnos."
    o "Bien."

    "FIN DEL EPISODIO 2"