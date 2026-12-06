const GROUPS = [
        { id:'brined',   title:'Рассольные сыры' },
        { id:'soft',     title:'Мягкие сыры' },
        { id:'hard',     title:'Твёрдые сыры' },
        { id:'rolls',    title:'Сырные рулеты' },
        { id:'dairy',    title:'Молочная продукция' },
        { id:'sweets',   title:'Сладости' },
        { id:'bakery',   title:'Выпечка' },
      ];
      const CHEESE_GROUP_IDS = new Set(['brined','soft','hard','rolls']);

      const PRODUCTS = [
        // ===== СЫРЫ: рассольные =====
        {
          id:'mozzarella',
          name:'Моцарелла',
          group:'brined',
          pricePerKg:2000,
          ico:'🧀',
          description:'Нити моцареллы в нежной оболочке. Срок хранения: 3–5 суток. Идеальна к салатам.',
          img:'mozzarella.webp',
          pieceWeightGrams:200
        },
        {
          id:'buratta',
          name:'Буратта',
          group:'brined',
          pricePerKg:2100,
          ico:'🧀',
          description:'Мешочек из моцареллы с начинкой из страчателлы. Срок хранения: 3–5 суток.',
          img:null,
          pieceWeightGrams:250
        },
        {
          id:'stracciatella',
          name:'Страчателла',
          group:'brined',
          pricePerKg:2150,
          ico:'🧀',
          description:'Нити моцареллы в сливках. Срок хранения: 5–7 суток.',
          img:'https://static.tildacdn.com/tild3832-6430-4462-b663-353438383930/stracciatella.webp'
        },
        {
          id:'suluguni',
          name:'Сулугуни',
          group:'brined',
          pricePerKg:1700,
          ico:'🧀',
          description:'Умеренно солёный, слоистый и эластичный. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild3238-3866-4366-a436-623236363261/suluguni.webp'
        },
        {
          id:'suluguni-smoked',
          name:'Сулугуни копчёный',
          group:'brined',
          pricePerKg:1800,
          ico:'💨',
          description:'С лёгкой копчёностью, плотная и эластичная структура. Срок хранения: 30 суток.',
          img:'https://static.tildacdn.com/tild6435-3838-4463-b431-353765323333/suluguni-smoked.webp'
        },
        {
          id:'imeretian',
          name:'Имеретинский',
          group:'brined',
          pricePerKg:1500,
          ico:'🧀',
          description:'Прекрасный рассольный сыр, подходит ко всем блюдам. Срок хранения: 7 суток.',
          img:'imeretian.webp'
        },
        {
          id:'imeretian-dill-garlic',
          name:'Имеретинский с зеленью и чесноком',
          group:'brined',
          pricePerKg:1600,
          ico:'🧄',
          description:'Свежий рассольный сыр с ароматной зеленью и чесноком. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild6435-3539-4337-a561-386438636230/__.webp'
        },

        {
          id:'halloumi',
          name:'Халлуми (классический)',
          group:'brined',
          pricePerKg:1950,
          ico:'🔥',
          description:'Идеален для жарки на сковороде или гриле — появляется хрустящая корочка. Можно есть и без обжарки. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild3161-6362-4130-b134-623331346238/halloumi.webp',
          pieceWeightGrams:225,
          pieceWeightRangeText:'200–250 г'
        },
        {
          id:'halloumi-paprika-oregano',
          name:'Халлуми с паприкой и орегано',
          group:'brined',
          pricePerKg:2100,
          ico:'🌶️',
          description:'Идеален для жарки или без обжарки. Средиземноморские нотки. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild3133-6165-4134-b335-396662633262/halloumi-paprika-ore.webp',
          pieceWeightGrams:225,
          pieceWeightRangeText:'200–250 г'
        },
        {
          id:'halloumi-tomato-basil-garlic',
          name:'Халлуми томат-базилик-чеснок',
          group:'brined',
          pricePerKg:2100,
          ico:'🍅',
          description:'Идеален для жарки, хрустящая корочка. Можно есть и без обжарки. Срок хранения: 7 суток.',
          img:'halloumi-tomato-basil-garlic.webp',
          pieceWeightGrams:225,
          pieceWeightRangeText:'200–250 г'
        },
        {
          id:'halloumi-tomato-paprika',
          name:'Халлуми с вялеными томатами',
          group:'brined',
          pricePerKg:2100,
          ico:'🍅',
          description:'Идеален для жарки, появляется корочка. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild3863-3030-4439-a439-653238303862/halloumi-tomato-papr.webp',
          pieceWeightGrams:225,
          pieceWeightRangeText:'200–250 г'
        },

        {
          id:'kosichka',
          name:'Сыр косичка',
          group:'brined',
          pricePerKg:1900,
          ico:'🥨',
          description:'Слегка солёный, подходит ко всему. Срок хранения: 7 суток.',
          img:null,
          pieceWeightGrams:200
        },
        {
          id:'kosichka-smoked',
          name:'Сыр косичка копчёная',
          group:'brined',
          pricePerKg:2000,
          ico:'💨',
          description:'Холодное копчение, лёгкая солёность. Срок хранения: 30 суток.',
          img:'kosichka-smoked.webp',
          pieceWeightGrams:200
        },
        {
          id:'spicy-klubok',
          name:'Пряные клубочки',
          group:'brined',
          pricePerKg:1950,
          ico:'🌶️',
          description:'Нестандартный вкусный сыр, не сильно солёный, нравится всем. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild3463-6166-4665-a439-323264653939/spicy-klubok.webp',
          pieceWeightGrams:150
        },

        // ===== СЫРЫ: мягкие =====
        {
          id:'ricotta',
          name:'Творожный сыр (рикотта)',
          group:'soft',
          pricePerKg:1400,
          ico:'🥛',
          description:'Нежный сыр, подходит и к бутербродам, и к блюдам. Срок хранения: 7 суток.',
          img:null
        },
        {
          id:'ricotta-herbs',
          name:'Творожный сыр с зеленью (рикотта)',
          group:'soft',
          pricePerKg:1500,
          ico:'🌿',
          description:'Нежный, свежий, универсальный — лучше попробовать! Срок хранения: 7 суток.',
          img:null
        },
        {
          id:'caciotta',
          name:'Качотта',
          group:'soft',
          pricePerKg:2200,
          ico:'🧀',
          description:'Мягкий итальянский сыр. Срок хранения: 7 суток.',
          img:'https://static.tildacdn.com/tild6165-3265-4834-a236-366661346562/caciotta.webp'
        },
        {
          id:'caciotta-fenugreek',
          name:'Качотта с пажитником',
          group:'soft',
          pricePerKg:2250,
          ico:'🌿',
          description:'С ореховым привкусом пажитника. Срок хранения: 7 суток.',
          img:null
        },

        {
          id:'panir-classic',
          name:'Адыгейский сыр (панир) классический',
          group:'soft',
          pricePerKg:1450,
          ico:'🧀',
          description:'Очень нежный, мягкий, молочный вкус. Срок хранения: 7 суток.',
          img:'panir-classic.webp'
        },
        {
          id:'panir-herbs',
          name:'Адыгейский сыр (панир) с зеленью',
          group:'soft',
          pricePerKg:1600,
          ico:'🌿',
          description:'Лёгкий, свежий, будто глоток прохладной воды в жару. Срок хранения: 7 суток.',
          img:'panir-herbs.webp'
        },
        {
          id:'panir-spicy',
          name:'Адыгейский сыр (панир) со специями',
          group:'soft',
          pricePerKg:1650,
          ico:'🌶️',
          description:'Вкус не острый и не перчёный. Очень нежный, ароматный, все специи подобраны в меру. Срок хранения: 7 суток.',
          img:'panir-spicy.webp'
        },
        {
          id:'panir-smoked',
          name:'Адыгейский копчёный (панир)',
          group:'soft',
          pricePerKg:1700,
          ico:'💨',
          description:'Приятный аромат копчёности, вкус гармоничный, без резкости. Срок хранения: 30 суток.',
          img:'panir-smoked.webp'
        },

        // ===== СЫРЫ: твёрдые =====
        {
          id:'hard-village',
          name:'Твёрдый деревенский сыр',
          group:'hard',
          pricePerKg:1600,
          ico:'🧀',
          description:'Твёрдый деревенский сыр готовится из творога с приправами, который обжаривается. Срок хранения: 7 суток.',
          img:'hard-village.webp'
        },
        {
          id:'hard-smoked',
          name:'Твёрдый копчёный сыр',
          group:'hard',
          pricePerKg:1800,
          ico:'💨',
          description:'Готовится из творога с приправами, обжаривается, затем коптится. Нежный копчёный вкус. Срок хранения: до 30 суток.',
          img:'https://static.tildacdn.com/tild6662-3930-4663-b132-316135626136/hard-smoked.webp'
        },

        // ===== СЫРНЫЕ РУЛЕТЫ =====
        {
          id:'rolls-olives-walnut',
          name:'Сырный рулет с маслинами и грецким орехом',
          group:'rolls',
          pricePerKg:1700,
          ico:'🥜',
          description:'Можно подать как закуску к любому столу — домашнему или праздничному. Срок хранения: 7 суток.',
          img:'rolls-olives-walnut.webp'
        },
        {
          id:'rolls-apricot-cedar',
          name:'Сырный рулет с курагой и кедровым орехом',
          group:'rolls',
          pricePerKg:1700,
          ico:'🍑',
          description:'Слегка сладковатый благодаря творожному сыру, кураге и орехам. Срок хранения: 7 суток.',
          img:'rolls-apricot-cedar.webp'
        },

        // ===== МОЛОЧКА =====
        {
          id:'milk',
          name:'Молоко',
          group:'dairy',
          pricePerL:150,
          ico:'🥛',
          description:'Молоко отборное цельное, охлаждённое. Как из детства! Срок хранения: 3–5 суток в холодильнике.',
          img:null
        },
        {
          id:'milk-topped',
          name:'Молоко топлёное',
          group:'dairy',
          pricePerL:250,
          ico:'🥛',
          description:'Настоящее цельное топлёное молоко. Имеет густоватую консистенцию, попробовав однажды — уже не разлюбишь! Срок хранения: 5–7 суток в холодильнике.',
          img:'https://static.tildacdn.com/tild3839-3163-4066-a633-306366346631/milk-topped.webp'
        },
        {
          id:'yogurt',
          name:'Йогурт',
          group:'dairy',
          pricePerL:260,
          ico:'🥛',
          description:'Самый настоящий йогурт, приготовленный исключительно из отборного молока и натуральной закваски. Нежный, освежающий вкус с лёгкой кислинкой. Срок хранения: 5 суток в холодильнике.',
          img:null
        },
        {
          id:'ryazhenka',
          name:'Ряженка',
          group:'dairy',
          pricePerL:280,
          ico:'🥛',
          description:'Натуральная ряженка из молока. Один из любимых напитков всех детей! Срок хранения: до 5 суток в холодильнике.',
          img:null
        },
        {
          id:'misti-dahi',
          name:'Мистхи-Дахи',
          group:'dairy',
          pricePerL:300,
          ico:'🥛',
          description:'Кисломолочный напиток. Срок хранения: 5 суток.',
          img:null
        },
        {
          id:'whey',
          name:'Сыворотка',
          group:'dairy',
          pricePerL:60,
          ico:'💧',
          description:'Молочный низкокалорийный продукт, получаемый в процессе изготовления творога или сыра. Срок хранения: 3 суток в холодильнике.',
          img:null
        },
        {
          id:'cream',
          name:'Сливки (33–36%)',
          group:'dairy',
          pricePerL:1450,
          ico:'🥛',
          description:'Натуральные свежие сливки. Срок хранения: 5 суток в холодильнике. На 3–4 сутки могут стать сметаной.',
          img:'https://static.tildacdn.com/tild3163-3665-4636-a537-303830323163/cream.webp'
        },
        {
          id:'tvorog',
          name:'Творог',
          group:'dairy',
          pricePerKg:700,
          ico:'🥛',
          description:'Творожный нежный вкус. «Зёрнышки» творога именно такие, какими и должны быть. А со сливками — ммм, просто сказка! Срок хранения: 3–5 суток в холодильнике. Отлично переносит заморозку.',
          img:'https://static.tildacdn.com/tild3136-3730-4134-b466-613138343764/tvorog.webp'
        },
        {
          id:'butter',
          name:'Сливочное масло (шарик)',
          group:'dairy',
          pricePerKg:2100,
          ico:'🧈',
          description:'Натуральное сливочное масло, как готовила бабушка: из отборного молока, взбивание непастеризованных сливок, всё вручную. Без добавления сахара или соли. Приблизительный вес шарика — 200 г, можно заказать любой вес.',
          img:'butter.webp',
          pieceWeightGrams:200
        },
        {
          id:'ghee',
          name:'Топлёное масло (ГХИ)',
          group:'dairy',
          pricePerKg:2900,
          ico:'🧈',
          description:'Состав: сливочное масло. Жирность ~99%. ГХИ — самое драгоценное, что можно взять из молока. Идеально для жарки. Срок хранения: больше 10 лет.',
          img:null
        },
        {
          id:'condensed-milk',
          name:'Варёная сгущёнка',
          group:'dairy',
          pricePerKg:1000,
          ico:'🥛',
          description:'Состав: цельное молоко, тростниковый сахар. Натуральная варёная сгущёнка, густая и карамельная. Осторожно — дети очень любят! Срок хранения: 7 суток в холодильнике.',
          img:null
        },
        {
          id:'tvorozhnaya-massa',
          name:'Творожная масса',
          group:'dairy',
          pricePerKg:850,
          ico:'🥛',
          description:'Творожная масса с изюмом, финиками, черносливом или курагой. Делается из творога, сливок и тростникового сахара. Идеальна для завтрака. Срок хранения: 5 суток в холодильнике.',
          img:'https://static.tildacdn.com/tild6630-3237-4430-b461-313634376333/tvorozhnaya-massa_.webp',
          flavors:['С изюмом','С финиками','С черносливом','С курагой']
        },

        // ===== СЛАДОСТИ =====
        {
          id:'sandesh-orange',
          name:'Сандеш апельсиновый',
          group:'sweets',
          pricePerUnit:300,
          ico:'🍮',
          description:'Нежный творожный десерт, в который влюбляются с первого укуса. Состав: цельное молоко, тростниковый сахар, цедра апельсина. Срок хранения: 5 суток в холодильнике.',
          img:'sandesh-orange.webp'
        },
        {
          id:'sandesh-walnut',
          name:'Сандеш с грецким орехом',
          group:'sweets',
          pricePerUnit:300,
          ico:'🍮',
          description:'Творожный десерт с грецким орехом — тает во рту. Состав: цельное молоко, тростниковый сахар, грецкий орех. Срок хранения: 5 суток.',
          img:'sandesh-walnut.webp'
        },
        {
          id:'sandesh-carob',
          name:'Сандеш с кэробом',
          group:'sweets',
          pricePerUnit:300,
          ico:'🍮',
          description:'Творожный десерт с шоколадным вкусом благодаря кэробу и кокосовой стружке. Срок хранения: 5 суток.',
          img:'https://static.tildacdn.com/tild6135-6337-4266-b764-613565386238/_.webp'
        },

        {
          id:'barfi-classic',
          name:'Бурфи классический (набор)',
          group:'sweets',
          pricePerUnit:350,
          ico:'🍮',
          description:'Нежный молочный десерт. В наборе 5 шт.',
          img:'https://static.tildacdn.com/tild3430-3231-4562-b164-366638313434/barfi-classic.webp'
        },
        {
          id:'barfi-hazelnut',
          name:'Бурфи с фундуком (набор)',
          group:'sweets',
          pricePerUnit:350,
          ico:'🍮',
          description:'Бурфи с фундуком, 5 шт в наборе.',
          img:'https://static.tildacdn.com/tild3065-3332-4466-a536-353130343264/barfi-hazelnut.webp'
        },
        {
          id:'barfi-sesame',
          name:'Бурфи кунжутный (набор)',
          group:'sweets',
          pricePerUnit:490,
          ico:'🍮',
          description:'Бурфи с кунжутом, 7 шт в наборе.',
          img:'https://static.tildacdn.com/tild3439-6135-4861-a531-316233303166/_.webp'
        },

        {
          id:'halva',
          name:'Халва',
          group:'sweets',
          pricePerUnit:200,
          ico:'🍯',
          description:'Самая настоящая халва, сильно отличается от магазинной. Натуральный состав: тростниковый сахар, вода, семена подсолнечника, сливочное масло. Срок хранения: 14 дней.',
          img:'https://static.tildacdn.com/tild3566-6566-4464-b531-306364646164/photo.webp'
        },
        {
          id:'potato-cake-5',
          name:'Пирожное «Картошка» (5 шт)',
          group:'sweets',
          pricePerUnit:400,
          ico:'🍰',
          description:'Домашние пирожные «Картошка» из цельнозерновой муки и варёной сгущёнки. В коробке 5 шт.',
          img:'https://static.tildacdn.com/tild3961-6133-4632-b162-396333663962/potato-cake-2.webp'
        },
        {
          id:'potato-cake-2',
          name:'Пирожное «Картошка» (2 шт)',
          group:'sweets',
          pricePerUnit:190,
          ico:'🍰',
          description:'Домашние пирожные «Картошка» (2 шт) из цельнозерновой муки и варёной сгущёнки.',
          img:'https://static.tildacdn.com/tild3961-6133-4632-b162-396333663962/potato-cake-2.webp'
        },

        // ===== ВЫПЕЧКА / ПЕЧЕНЬЕ / ТОРТЫ =====
        {
          id:'cookies-tvorog',
          name:'Печенье творожное',
          group:'bakery',
          pricePerKg:600,
          ico:'🍪',
          description:'Мягкое домашнее печенье на твороге.',
          img:null
        },
        {
          id:'cookies-oat',
          name:'Печенье овсяное',
          group:'bakery',
          pricePerKg:600,
          ico:'🍪',
          description:'Овсяное печенье к чаю.',
          img:null
        },
        {
          id:'cookies-nut',
          name:'Ореховые пальчики',
          group:'bakery',
          pricePerKg:700,
          ico:'🍪',
          description:'Печенье с орехами — хрустящие пальчики.',
          img:'https://static.tildacdn.com/tild3035-6230-4434-b363-303434366630/cookies-nut.webp'
        },
        {
          id:'cookies-carob',
          name:'Печенье кэробовое',
          group:'bakery',
          pricePerKg:600,
          ico:'🍪',
          description:'Печенье с кэробом вместо какао.',
          img:null
        },
        {
          id:'cookies-sandy',
          name:'Печенье песочное',
          group:'bakery',
          pricePerKg:600,
          ico:'🍪',
          description:'Рассыпчатое песочное печенье.',
          img:null
        },

        {
          id:'muffin-plain',
          name:'Кексы обычные',
          group:'bakery',
          pricePerKg:500,
          ico:'🧁',
          description:'Домашние кексы.',
          img:null
        },
        {
          id:'muffin-carob',
          name:'Кексы с кэробом',
          group:'bakery',
          pricePerKg:550,
          ico:'🧁',
          description:'Кексы с кэробом.',
          img:null
        },
        {
          id:'muffin-raisin',
          name:'Кексы с изюмом',
          group:'bakery',
          pricePerKg:550,
          ico:'🧁',
          description:'Кексы с изюмом.',
          img:'https://static.tildacdn.com/tild3465-3162-4436-a235-363763383339/muffin-raisin.webp'
        },

        {
          id:'casserole-plain',
          name:'Творожная запеканка',
          group:'bakery',
          pricePerUnit:260,
          ico:'🍮',
          description:'Домашняя творожная запеканка без добавок.',
          img:null
        },
        {
          id:'casserole-raisin',
          name:'Творожная запеканка с изюмом',
          group:'bakery',
          pricePerUnit:260,
          ico:'🍮',
          description:'Запеканка с изюмом.',
          img:null
        },

        {
          id:'crazy-cake',
          name:'Сумасшедший пирог',
          group:'bakery',
          pricePerUnit:600,
          ico:'🍰',
          description:'Домашний пирог к чаю.',
          img:null
        },
        {
          id:'coconut-kuchen-1kg',
          name:'Кокосовый пирог 1 кг',
          group:'bakery',
          pricePerUnit:1800,
          ico:'🍰',
          description:'Кокосовый пирог (форма ~1 кг).',
          img:null
        },
        {
          id:'coconut-kuchen-05kg',
          name:'Кокосовый пирог 0.5 кг',
          group:'bakery',
          pricePerUnit:1000,
          ico:'🍰',
          description:'Кокосовый пирог (форма ~0.5 кг).',
          img:null
        },
        {
          id:'napoleon-1kg',
          name:'Торт «Наполеон» 1 кг',
          group:'bakery',
          pricePerUnit:1300,
          ico:'🍰',
          description:'Классический Наполеон (около 1 кг).',
          img:null
        },
        {
          id:'napoleon-05kg',
          name:'Торт «Наполеон» 0.5 кг',
          group:'bakery',
          pricePerUnit:750,
          ico:'🍰',
          description:'Классический Наполеон (около 0.5 кг).',
          img:null
        },
        {
          id:'apple-pie',
          name:'Яблочный пирог',
          group:'bakery',
          pricePerUnit:560,
          ico:'🥧',
          description:'Домашний яблочный пирог.',
          img:null
        },

        {
          id:'bliny-10',
          name:'Блины (10 шт)',
          group:'bakery',
          pricePerUnit:330,
          ico:'🥞',
          description:'Тонкие блинчики, 10 шт.',
          img:null
        },
        {
          id:'bliny-5',
          name:'Блины (5 шт)',
          group:'bakery',
          pricePerUnit:220,
          ico:'🥞',
          description:'Тонкие блинчики, 5 шт.',
          img:null
        },
        {
          id:'bliny-tvorog-5',
          name:'Блины с творогом/изюмом (5 шт)',
          group:'bakery',
          pricePerUnit:300,
          ico:'🥞',
          description:'Блины с начинкой из творога или творога с изюмом.',
          img:null
        },

        {
          id:'syrniki-10',
          name:'Сырники (10 шт)',
          group:'bakery',
          pricePerUnit:520,
          ico:'🥞',
          description:'Домашние сырники, 10 шт.',
          img:null
        },
        {
          id:'syrniki-5',
          name:'Сырники (5 шт)',
          group:'bakery',
          pricePerUnit:280,
          ico:'🥞',
          description:'Домашние сырники, 5 шт.',
          img:null
        },

        {
          id:'chapati-10',
          name:'Чапати (10 шт)',
          group:'bakery',
          pricePerUnit:270,
          ico:'🫓',
          description:'Состав: мука пшеничная высшего сорта, ржаная мука, вода, соль, сливочное масло. Срок хранения: 2 суток в холодильнике.',
          img:'https://static.tildacdn.com/tild6332-6239-4538-b839-356132356236/chapati-10.webp'
        },
        {
          id:'chapati-wholewheat-10',
          name:'Чапати цельнозерновые (10 шт)',
          group:'bakery',
          pricePerUnit:320,
          ico:'🫓',
          description:'Чапати из цельнозерновой муки.',
          img:null
        },
      ];

      // спец-правила вариантов
      const VARIANT_RULES = {
        // позиционные сыры
        'mozzarella': { type:'fixed', options:['1 шт (≈200 г)'] },
        'buratta':    { type:'fixed', options:['1 шт (≈250 г)'] },

        'halloumi':                        { type:'fixed', options:['1 шт (≈250 г)'] },
        'halloumi-paprika-oregano':        { type:'fixed', options:['1 шт (≈250 г)'] },
        'halloumi-tomato-basil-garlic':    { type:'fixed', options:['1 шт (≈250 г)'] },
        'halloumi-tomato-paprika':         { type:'fixed', options:['1 шт (≈250 г)'] },

        'kosichka':        { type:'fixed', options:['1 шт (≈200 г)'] },
        'kosichka-smoked': { type:'fixed', options:['1 шт (≈200 г)'] },
        'spicy-klubok':    { type:'fixed', options:['1 шт (≈150 г)'] },

        // литры
        'milk':       { type:'fixed', options:['0.5 л','1 л'] },
        'milk-topped':{ type:'fixed', options:['0.5 л','1 л'] },
        'yogurt':     { type:'fixed', options:['0.5 л','1 л'] },
        'ryazhenka':  { type:'fixed', options:['0.5 л','1 л'] },
        'misti-dahi': { type:'fixed', options:['0.5 л','1 л'] },
        'whey':       { type:'fixed', options:['1 л'] },
        'cream':      { type:'fixed', options:['0.2 л','0.5 л','1 л'] },

        // творог / масса / сгущёнка
        'tvorog':          { type:'weight', unit:'г', step:250, min:250, max:2000 },
        'tvorozhnaya-massa': { type:'weight', unit:'г', step:100, min:200, max:2000 },
        'condensed-milk':  { type:'weight', unit:'г', step:100, min:200, max:2000 },

        // масло
        'butter': { type:'fixed', options:['1 шт (≈200 г)'] },
        'ghee':   { type:'fixed', options:['200 г','500 г','1000 г'] },

        // сладости наборами
        'sandesh-orange': { type:'fixed', options:['1 набор (5 шт)'] },
        'sandesh-walnut': { type:'fixed', options:['1 набор (5 шт)'] },
        'sandesh-carob':  { type:'fixed', options:['1 набор (5 шт)'] },
        'barfi-classic':  { type:'fixed', options:['1 набор (5 шт)'] },
        'barfi-hazelnut': { type:'fixed', options:['1 набор (5 шт)'] },
        'barfi-sesame':   { type:'fixed', options:['1 набор (7 шт)'] },
        'halva':          { type:'fixed', options:['0.2 кг'] },
        'potato-cake-5':  { type:'fixed', options:['5 шт'] },
        'potato-cake-2':  { type:'fixed', options:['2 шт'] },

        // печенье / кексы по весу
        'cookies-tvorog': { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'cookies-oat':    { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'cookies-nut':    { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'cookies-carob':  { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'cookies-sandy':  { type:'weight', unit:'г', step:50, min:200, max:2000 },

        'muffin-plain':  { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'muffin-carob':  { type:'weight', unit:'г', step:50, min:200, max:2000 },
        'muffin-raisin': { type:'weight', unit:'г', step:50, min:200, max:2000 },

        // запеканки / пироги / торты
        'casserole-plain':      { type:'fixed', options:['1 шт'] },
        'casserole-raisin':     { type:'fixed', options:['1 шт'] },
        'crazy-cake':           { type:'fixed', options:['1 шт'] },
        'coconut-kuchen-1kg':   { type:'fixed', options:['1 торт (1 кг)'] },
        'coconut-kuchen-05kg':  { type:'fixed', options:['1 торт (0.5 кг)'] },
        'napoleon-1kg':         { type:'fixed', options:['1 торт (1 кг)'] },
        'napoleon-05kg':        { type:'fixed', options:['1 торт (0.5 кг)'] },
        'apple-pie':            { type:'fixed', options:['1 пирог'] },

        // блины / сырники / чапати
        'bliny-10':         { type:'fixed', options:['10 шт'] },
        'bliny-5':          { type:'fixed', options:['5 шт'] },
        'bliny-tvorog-5':   { type:'fixed', options:['5 шт'] },
        'syrniki-10':       { type:'fixed', options:['10 шт'] },
        'syrniki-5':        { type:'fixed', options:['5 шт'] },
        'chapati-10':       { type:'fixed', options:['10 шт'] },
        'chapati-wholewheat-10': { type:'fixed', options:['10 шт'] },
      };

      