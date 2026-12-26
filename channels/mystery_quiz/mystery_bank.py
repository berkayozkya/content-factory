"""
Curated 2-Part Mystery & Trivia Story Bank for Turkish Audience (Channel 4)
(content-factory/channels/mystery_quiz/mystery_bank.py)

24 Deeply Researched True Stories x 2 Parts = 48 Daily Videos (ZERO spoilers in Part 1!):
  - 12 Open-Ended True Mysteries ('open') + 12 A/B/C Multiple-Choice Mysteries ('abc')
  - Strict 2-Part Narrative Split:
      * Part 1 (Day 1 — SORU): Hook + 3 pre-reveal setup/clue beats + Cliffhanger Question + Comment CTA
      * Part 2 (Day 2 — CEVAP): 3-sec Recap + Big Reveal Banner + 3 post-reveal twist/aftermath beats + Return CTA
"""

MYSTERY_BANK = [
    # -------------------------------------------------------------------------
    # 01 — OPEN MYSTERY: Titanik'te Buzlu Suda 2 Saat Hayatta Kalan Adam
    # -------------------------------------------------------------------------
    {
        "id": "titanic_baker",
        "mode": "open",
        "category": "TARİH GİZEMİ",
        "title": "TİTANİK'İN İMKANSIZ KURTULUŞU",
        "part1": {
            "hook": "1912 gecesi Titanik batarken su eksi iki dereceydi.",
            "beats": [
                {
                    "tag": "OLAY",
                    "headline": "15 DAKİKADA DONMA",
                    "body": "O gece okyanusa düşen yüzlerce insan soğuk şokundan yalnızca 15 dakika içinde hayatını kaybetti.",
                    "tts": "O gece okyanusa düşen yüzlerce insan, soğuk şokundan yalnızca on beş dakika içinde hayatını kaybetti.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "SON ANA KADAR BEKLEDİ",
                    "body": "Ama geminin baş fırıncısı Charles Joughin, filikaya binmeyi reddedip yerini kadınlara ve çocuklara verdi.",
                    "tts": "Ama geminin baş fırıncısı Çarlz Cokin, filikaya binmeyi reddedip yerini kadınlara ve çocuklara verdi.",
                },
                {
                    "tag": "İPUCU 02",
                    "headline": "İKİ SAAT SUDA KALDI",
                    "body": "Gemi tamamen batınca karanlık buzlu suya atladı ve tam 2 saat sonra tek bir donma yanığı olmadan kurtarıldı.",
                    "tts": "Gemi tamamen batınca karanlık buzlu suya atladı, ve tam iki saat sonra tek bir donma yanığı bile olmadan kurtarıldı.",
                },
            ],
            "question": "Peki sence Charles o buzlu suda 2 saat nasıl hayatta kaldı?",
            "tts_question": "Peki sence Çarlz o buzlu suda iki saat boyunca nasıl hayatta kaldı? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "TAHMİNİNİ YORUMLARA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Titanik'in fırıncısı buzlu suda 2 saat nasıl sağ kaldı?",
            "tts_recap": "Dün sormuştuk. Titanik'in baş fırıncısı eksi iki derecedeki suda iki saat boyunca nasıl hayatta kaldı?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "PANİK YAPMAMASI & AĞIR VİSKİ!",
            "tts_reveal": "Cevap inanılmaz ama gerçek! Batmadan önce kamarasına gidip bolca viski içmişti, ve bu yüzden soğuk şokuna girip paniklemedi.",
            "beats": [
                {
                    "tag": "BİLİMSEL SEBEP",
                    "headline": "SOĞUK ŞOKUNU ATLATTI",
                    "body": "İnsanları ilk dakikalarda öldüren şey soğuktan çok panikle su yutmak. Charles alkolün rahatlığıyla hiç çırpınmadı.",
                    "tts": "İnsanları ilk dakikalarda öldüren şey soğuktan çok panikle su yutmak. Çarlz alkolün verdiği rahatlıkla hiç çırpınmadı.",
                },
                {
                    "tag": "HİKAYENİN KALANI",
                    "headline": "SAÇI BİLE ISLANMADI",
                    "body": "Gemi dikilip batarken en uçtaki demir korkuluktan bir asansörden iner gibi suya süzüldü; ifadesinde başının hiç suya girmediğini söyledi.",
                    "tts": "Gemi dikilip batarken en uçtaki korkuluktan bir asansörden iner gibi suya süzüldü. İfadesinde başının hiç suya girmediğini bile söyledi.",
                },
                {
                    "tag": "SONRA NE OLDU?",
                    "headline": "BİR GEMİ KAZASI DAHA!",
                    "body": "Üstelik bu son kazası değildi: İkinci Dünya Savaşı'nda battığı başka bir gemiden de sağ kurtulup 78 yaşına kadar yaşadı.",
                    "tts": "Üstelik bu son kazası da değildi. İkinci Dünya Savaşı'nda battığı başka bir gemiden de sağ kurtulup yetmiş sekiz yaşına kadar yaşadı.",
                },
            ],
            "tts_outro": "Dün doğru tahmin edenler yorumlarda buluşsun! Yarın yepyeni bir gizem geliyor.",
            "cta": "DÜN DOĞRU BİLENLER YORUMLARA! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 02 — ABC TRIVIA MYSTERY: Uçak Pencerelerindeki Küçük Delik
    # -------------------------------------------------------------------------
    {
        "id": "airplane_window_hole",
        "mode": "abc",
        "category": "BİLİM & MÜHENDİSLİK",
        "title": "UÇAK CAMINDAKİ GİZEMLİ DELİK",
        "part1": {
            "hook": "Uçakta cam kenarına oturduğunda o minik deliği mutlaka görmüşsündür.",
            "beats": [
                {
                    "tag": "DETAY",
                    "headline": "3 KATMANLI CAM",
                    "body": "Bir yolcu uçağının penceresi aslında tek parça değil; dış, orta ve iç olmak üzere 3 ayrı akrilik katmandan oluşur.",
                    "tts": "Bir yolcu uçağının penceresi aslında tek parça değil. Dış, orta ve iç olmak üzere üç ayrı akrilik katmandan oluşur.",
                },
                {
                    "tag": "GARİPLİK",
                    "headline": "ORTA CAMDA MİNİK DELİK",
                    "body": "On bin metre yükseklikte dışarısı eksi elli dereceyken, mühendisler tam orta camın altına bilerek iğne ucu kadar bir delik açar.",
                    "tts": "On bin metre yükseklikte dışarısı eksi elli dereceyken, mühendisler tam orta camın altına bilerek iğne ucu kadar bir delik açar.",
                },
                {
                    "tag": "HAYATİ GÖREV",
                    "headline": "ÜRETİM HATASI DEĞİL!",
                    "body": "İlk bakışta üretim hatası gibi duran bu delik, aslında tüm modern yolcu uçaklarında zorunlu tutulan hayati bir mühendislik detayı.",
                    "tts": "İlk bakışta üretim hatası gibi duran bu minik delik, aslında tüm modern yolcu uçaklarında zorunlu tutulan hayati bir mühendislik detayı.",
                },
            ],
            "options": [
                "A) Kabin içi gürültüsünü azaltmak",
                "B) Basıncı dengeleyip dış camı korumak",
                "C) Camın güneşten erimesini önlemek",
            ],
            "correct_opt": "B",
            "question": "Sence uçak camındaki bu deliğin gerçek görevi hangisi?",
            "tts_question": "Sence bu deliğin gerçek görevi hangisi? A, gürültüyü azaltmak. B, basıncı dengelemek. C, güneşten korumak. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Uçak camının ortasındaki o minik delik ne işe yarar?",
            "tts_recap": "Dün sormuştuk. Uçak camının tam ortasındaki o küçücük delik neden orada?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) BASINCI DENGELEMEK!",
            "tts_reveal": "Doğru cevap B şıkkı! Adı nefes deliği ve hayati görevi kabin basıncını dengelemek.",
            "beats": [
                {
                    "tag": "NASIL ÇALIŞIR?",
                    "headline": "YÜKÜ DIŞ CAM TAŞIR",
                    "body": "Delik sayesinde kabin havası orta camdan geçer; böylece tüm devasa basınç farkını en kalın olan dış cam tek başına karşılar.",
                    "tts": "Bu delik sayesinde kabin havası orta camdan geçer. Böylece tüm devasa basınç farkını en kalın olan dış cam tek başına karşılar.",
                },
                {
                    "tag": "GİZLİ YEDEK PLAN",
                    "headline": "DIŞ CAM ÇATLARSA...",
                    "body": "Eğer dış cam uçuş sırasında kırılırsa, hiç yorulmamış olan orta cam anında devreye girip uçağı güvenle yere indirir.",
                    "tts": "Eğer dış cam uçuş sırasında çatlar ya da kırılırsa, o ana kadar hiç yorulmamış orta cam anında devreye girip uçağı güvenle yere indirir.",
                },
                {
                    "tag": "BONUS GÖREV",
                    "headline": "BUĞULANMAYI DA ENGELLER",
                    "body": "Aynı delik camlar arasındaki nemi de tahliye eder; gökyüzünü buzlanmadan net görmemizin sebebi de yine o minik deliktir.",
                    "tts": "Aynı delik camlar arasındaki nemi de tahliye eder. Gökyüzünü buzlanmadan net görmemizin sebebi de yine o küçücük deliktir.",
                },
            ],
            "tts_outro": "B şıkkını bilenleri tebrik ediyorum! Yarın yeni bir gizemle görüşürüz.",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ SORU",
        },
    },

    # -------------------------------------------------------------------------
    # 03 — OPEN MYSTERY: 1962'de İsviçre Alpleri'ndeki Sahte Çiftlik Evleri
    # -------------------------------------------------------------------------
    {
        "id": "swiss_fake_houses",
        "mode": "open",
        "category": "GİZLİ TARİH",
        "title": "İSVİÇRE'NİN SAHTE KÖY EVLERİ",
        "part1": {
            "hook": "İsviçre Alpleri'nde kartpostal gibi görünen bazı köy evlerine asla giremezsin.",
            "beats": [
                {
                    "tag": "TUHAFLIK",
                    "headline": "PERDELERİ HİÇ AÇILMIYOR",
                    "body": "Köylerin tam ortasında duran bu ahşap evlerin bacasından duman çıkmaz, ışıkları yanmaz ve kapıları hep kilitlidir.",
                    "tts": "Köylerin tam ortasında duran bu şirin ahşap evlerin bacasından duman çıkmaz, ışıkları yanmaz ve kapıları hep kilitlidir.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "PENCERELER BOYA!",
                    "body": "Yakından bakıldığında çiçekli perdelerin ve ahşap panjurların aslında beton duvara incecik boyanmış birer illüzyon olduğu görülür.",
                    "tts": "Yakından bakıldığında çiçekli perdelerin ve ahşap panjurların, aslında kalın beton duvara boyanmış birer illüzyon olduğu görülür.",
                },
                {
                    "tag": "İPUCU 02",
                    "headline": "250'DEN FAZLA VAR",
                    "body": "Üstelik bu gizemli sahte evlerden İsviçre'nin stratejik dağ geçitlerinde 250'den fazla inşa edildi.",
                    "tts": "Üstelik bu gizemli sahte evlerden İsviçre'nin dağ geçitlerinde iki yüz elliden fazla inşa edildi.",
                },
            ],
            "question": "Peki sence bu kartpostal gibi sahte evlerin içinde aslında ne saklı?",
            "tts_question": "Peki sence bu kartpostal gibi sahte köy evlerinin içinde aslında ne saklı? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE İÇERİDE NE VAR? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: İsviçre'deki pencereleri boyalı o 250 sahte evin içinde ne var?",
            "tts_recap": "Dün sormuştuk. İsviçre Alpleri'ndeki o pencereleri boyalı iki yüz elli sahte köy evinin içinde aslında ne saklı?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "GİZLİ TOPÇU SİLAHLARI & SIĞINAKLAR!",
            "tts_reveal": "Cevap tüyler ürpertici! O şirin evlerin hepsi İkinci Dünya Savaşı'ndan kalma gizli askeri topçu bataryaları ve yeraltı sığınakları.",
            "beats": [
                {
                    "tag": "SAVAŞ TAKTİĞİ",
                    "headline": "PENCERE AÇILINCA TOP ÇIKIYOR",
                    "body": "Olası bir işgalde o boyalı sahte ahşap duvarlar yana kayıyor ve arkasından vadideki yolları hedef alan dev tanksavar topları çıkıyordu.",
                    "tts": "Olası bir işgalde o boyalı sahte duvarlar yana kayıyor, ve arkasından vadideki tüm yolları hedef alan dev tanksavar topları çıkıyordu.",
                },
                {
                    "tag": "SOĞUK SAVAŞ SIRRI",
                    "headline": "KÖPRÜLER BİLE TUZAKLIYDI",
                    "body": "İsviçre sadece evleri gizlemekle kalmadı; 2014 yılına kadar ülkedeki 3.000 köprü ve tüneli de istila anında patlatılmak üzere hazır tuttu.",
                    "tts": "İsviçre sadece evleri gizlemekle kalmadı. İki bin on dört yılına kadar üç bin köprü ve tüneli de işgal anında patlatılmak üzere hazır tuttu.",
                },
                {
                    "tag": "BUGÜN NE OLDU?",
                    "headline": "MÜZE VE VERİ MERKEZİ",
                    "body": "Bugün bu gizli kalelerin bazıları turistlere açıldı, bazıları ise dünyanın en güvenli yeraltı banka kasalarına ve veri merkezlerine dönüştürüldü.",
                    "tts": "Bugün bu gizli kalelerin bazıları müze oldu, bazıları ise dünyanın en güvenli yeraltı veri merkezlerine dönüştürüldü.",
                },
            ],
            "tts_outro": "Askeri sığınak olduğunu tahmin edebildin mi? Yarın yepyeni bir gizemde buluşalım!",
            "cta": "DOĞRU TAHMİN ETTİN Mİ? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 04 — ABC TRIVIA MYSTERY: Kırmızı Boğalar Gerçekten Kırmızıya mı Kızar?
    # -------------------------------------------------------------------------
    {
        "id": "bull_red_color",
        "mode": "abc",
        "category": "DOĞA & BİLİM",
        "title": "BOĞALAR VE KIRMIZI PELERİN MİTİ",
        "part1": {
            "hook": "Çocukluğumuzdan beri boğaların kırmızı rengi görünce çıldırdığını duyduk.",
            "beats": [
                {
                    "tag": "DENEY",
                    "headline": "ÜÇ FARKLI RENK",
                    "body": "Bilim insanları bir arenaya aynı anda kırmızı, beyaz ve mavi pelerin taşıyan 3 hareketsiz manken koyup boğayı serbest bıraktı.",
                    "tts": "Bilim insanları bir arenaya aynı anda kırmızı, beyaz ve mavi pelerin giydirilmiş üç hareketsiz manken koyup boğayı serbest bıraktı.",
                },
                {
                    "tag": "ŞAŞIRTICI SONUÇ",
                    "headline": "KIRMIZIYA BAKMADI BİLE",
                    "body": "Boğa kırmızı mankenin önünden sakince geçip gitti; ta ki uzaktaki başka bir renkteki kumaş rüzgarla sallanana kadar.",
                    "tts": "Boğa kırmızı mankenin önünden sakince geçip gitti. Ta ki uzaktaki başka bir renkteki kumaş hafifçe sallanana kadar.",
                },
                {
                    "tag": "SORU",
                    "headline": "NEDEN HEP KIRMIZI?",
                    "body": "Boğalar aslında kırmızı rengi göremiyor bile. Peki o halde matadorlar yüzlerce yıldır neden özellikle kırmızı pelerin seçiyor?",
                    "tts": "Boğalar aslında kırmızı rengi göremiyor bile. Peki matadorlar yüzlerce yıldır neden özellikle kırmızı pelerin kullanıyor?",
                },
            ],
            "options": [
                "A) Güneş ışığını yansıtıp boğanın gözünü almak",
                "B) Kan lekelerini izleyiciden gizlemek",
                "C) İspanya kraliyet yasası zorunlu kıldığı için",
            ],
            "correct_opt": "B",
            "question": "Sence kırmızı pelerin kullanılmasının gerçek sebebi hangisi?",
            "tts_question": "Sence kırmızı pelerin seçilmesinin gerçek sebebi hangisi? A, güneş yansıtmak. B, kan lekelerini gizlemek. C, kraliyet yasası. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Boğalar kırmızıyı görmüyorsa matadorlar neden hep kırmızı pelerin taşır?",
            "tts_recap": "Dün sormuştuk. Boğalar kırmızıyı göremiyorsa matadorlar neden yüzlerce yıldır kırmızı pelerin kullanıyor?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) KAN LEKELERİNİ GİZLEMEK!",
            "tts_reveal": "Doğru cevap B şıkkı! Kırmızı pelerin boğayı kızdırmak için değil, kan lekelerini seyirciden saklamak için seçildi.",
            "beats": [
                {
                    "tag": "BİYOLOJİ",
                    "headline": "BOĞALAR RENK KÖRÜ",
                    "body": "Sığırlar dikromatik görüşe sahiptir; yani kırmızıyı sarımsı gri tonlarda görürler. Onları saldırtan şey renk değil, kumaşın ani hareketidir.",
                    "tts": "Sığırlar kırmızı rengi sarımsı gri tonlarda görür. Onları saldırtan şey kesinlikle renk değil, kumaşın ani sallanma hareketidir.",
                },
                {
                    "tag": "GİZLİ DETAY",
                    "headline": "BAŞTA PEMBE KULLANILIR",
                    "body": "Hatta gösterinin ilk bölümünde matadorlar aslında parlak pembe ve sarı büyük pelerinler kullanır; kırmızı pelerin sadece final anında çıkar.",
                    "tts": "Hatta gösterinin ilk bölümünde matadorlar pembe ve sarı pelerinler kullanır. Küçük kırmızı pelerin sadece final anında çıkar.",
                },
                {
                    "tag": "PSİKOLOJİ",
                    "headline": "SEYİRCİYİ ETKİLEMEK",
                    "body": "Kırmızı renk boğada hiçbir etki yaratmaz ama insan beyninde adrenalin ve tehlike hissini tetiklediği için tribündeki heyecanı artırır.",
                    "tts": "Kırmızı renk boğayı etkilemez ama insan beyninde tehlike hissini tetiklediği için sadece tribündeki heyecanı artırır.",
                },
            ],
            "tts_outro": "B şıkkını doğru bildin mi? Yarın yepyeni bir gizem seni bekliyor!",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ SORU",
        },
    },

    # -------------------------------------------------------------------------
    # 05 — OPEN MYSTERY: İkinci Dünya Savaşı Uçaklarındaki Kurşun Delikleri (Abraham Vald)
    # -------------------------------------------------------------------------
    {
        "id": "survivorship_plane",
        "mode": "open",
        "category": "PSİKOLOJİ & MANTIK",
        "title": "KURŞUN DELİKLİ UÇAK BİLMECESİ",
        "part1": {
            "hook": "İkinci Dünya Savaşı'nda bir matematikçi tek bir cümleyle binlerce pilotun hayatını kurtardı.",
            "beats": [
                {
                    "tag": "SORUN",
                    "headline": "ÇOK FAZLA UÇAK DÜŞÜYORDU",
                    "body": "Müttefik uçakları görevden delik deşik dönüyordu. Komutanlar uçakları ekstra zırhla kaplamaya karar verdi ama tüm uçağı kaplamak çok ağırdı.",
                    "tts": "Savaş uçakları görevden delik deşik dönüyordu. Komutanlar ekstra zırh takmak istedi ama tüm uçağı kaplamak çok ağırdı.",
                },
                {
                    "tag": "VERİ HARİTASI",
                    "headline": "KANATLAR DELİK DEŞİK",
                    "body": "Üsse dönen yüzlerce uçak incelendi: Kanatlarda ve kuyrukta yüzlerce kurşun deliği vardı, ama motor ve kokpitte neredeyse hiç delik yoktu.",
                    "tts": "Üsse dönen yüzlerce uçak incelendi. Kanatlarda ve kuyrukta yüzlerce kurşun deliği vardı, ama motor ve kokpitte neredeyse hiç delik yoktu.",
                },
                {
                    "tag": "KRİTİK KARAR",
                    "headline": "KOMUTANLAR YANILDI",
                    "body": "Generaller 'en çok vurulan kanatlara zırh takalım' dedi; fakat matematikçi Abraham Vald ayağa kalkıp tam tersini emretti.",
                    "tts": "Generaller en çok vurulan kanatlara zırh takalım dedi. Ama matematikçi Abraham Vald ayağa kalkıp tam tersini söyledi.",
                },
            ],
            "question": "Peki sence Vald neden deliksiz yerlere zırh takılmasını istedi?",
            "tts_question": "Peki sence matematikçi Vald neden kurşun deliği olmayan yerlere zırh takılmasını istedi? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "MANTIĞI ÇÖZDÜN MÜ? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Matematikçi neden kurşunsuz motor ve kokpite zırh takılmasını istedi?",
            "tts_recap": "Dün sormuştuk. Matematikçi Abraham Vald neden kurşun deliği olmayan motor ve kokpite zırh takılmasını istedi?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "HAYATTA KALMA YANILGISI!",
            "tts_reveal": "Cevap dahiyane! İncelenen uçaklar sadece eve dönebilenlerdi. Motorundan vurulan uçaklar zaten denize düştüğü için pistte yoktu!",
            "beats": [
                {
                    "tag": "DEHA AN",
                    "headline": "EKSİK VERİYİ GÖRDÜ",
                    "body": "Kanatlarında onlarca delikle geri dönebilen uçaklar, aslında kanatların zırha ihtiyacı olmadığını kanıtlıyordu. Asıl ölümcül bölge boş görünen motordu.",
                    "tts": "Kanatlarında onlarca delikle geri dönebilen uçaklar, aslında kanatların zırha ihtiyacı olmadığını kanıtlıyordu. Asıl ölümcül bölge boş görünen motordu.",
                },
                {
                    "tag": "GÜNLÜK HAYAT TUZAĞI",
                    "headline": "BUGÜN DE AYNI HATAYI YAPIYORUZ",
                    "body": "Buna 'Hayatta Kalma Yanılgısı' denir. Üniversiteyi bırakıp milyarder olan 3 kişiyi görürüz ama bırakıp batan 300.000 kişiyi görmeyiz.",
                    "tts": "Buna hayatta kalma yanılgısı denir. Okulu bırakıp milyarder olan üç kişiyi görürüz, ama bırakıp batan yüz binlerce kişiyi hiç görmeyiz.",
                },
                {
                    "tag": "TARİHİ SONUÇ",
                    "headline": "BİNLERCE PİLOT KURTULDU",
                    "body": "Vald'ın uyarısı sayesinde zırhlar motor ve kokpite takıldı; uçak kayıpları rekor düzeyde düştü ve bu yöntem modern veri biliminin temeli oldu.",
                    "tts": "Vald'ın uyarısı sayesinde zırhlar motor ve kokpite takıldı, ve uçak kayıpları hızla düştü. Bu yaklaşım modern veri biliminin temel taşlarından biri oldu.",
                },
            ],
            "tts_outro": "Bu mantığı dün çözebilen kaç kişi vardı? Yorumlarda kendini göster, yarın yeni gizem!",
            "cta": "DÜN ÇÖZEBİLENLER YORUMLARA! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 06 — ABC TRIVIA MYSTERY: Eyfel Kulesi Neden Yazın Daha Uzun?
    # -------------------------------------------------------------------------
    {
        "id": "eiffel_summer_height",
        "mode": "abc",
        "category": "FİZİK & DÜNYA",
        "title": "EYFEL KULESİ YAZIN BÜYÜYOR!",
        "part1": {
            "hook": "Paris'teki Eyfel Kulesi yaz aylarında kışa göre gerçekten daha uzun oluyor.",
            "beats": [
                {
                    "tag": "GERÇEK VERİ",
                    "headline": "300 METRELİK DEV DEMİR",
                    "body": "Eyfel Kulesi tam 7.300 ton dökme demirle, 18.000'den fazla parçanın perçinlenmesiyle inşa edildi.",
                    "tts": "Eyfel Kulesi tam yedi bin üç yüz ton demirle, on sekiz binden fazla parçanın birleştirilmesiyle inşa edildi.",
                },
                {
                    "tag": "ÖLÇÜM",
                    "headline": "KIŞIN KISALIYOR",
                    "body": "Hava sıcaklığı kışın sıfırın altına indiğinde kule hafifçe çekilirken, temmuz sıcağında belirgin biçimde yükselir ve hatta hafifçe yana eğilir.",
                    "tts": "Hava sıcaklığı kışın sıfırın altına indiğinde kule hafifçe kısalır, temmuz sıcağında ise gözle ölçülür biçimde uzar.",
                },
                {
                    "tag": "TAHMİN ET",
                    "headline": "NE KADAR UZAR?",
                    "body": "Peki sıcak bir Paris yazında Eyfel Kulesi'nin boyu kışa göre ortalama ne kadar uzayabiliyor?",
                    "tts": "Peki sıcak bir Paris yazında Eyfel Kulesi'nin boyu kışa göre ortalama ne kadar uzayabiliyor?",
                },
            ],
            "options": [
                "A) Yaklaşık 1 santimetre",
                "B) Yaklaşık 15 santimetre",
                "C) Yaklaşık 1.5 metre",
            ],
            "correct_opt": "B",
            "question": "Sence Eyfel Kulesi yaz sıcağında kaç santimetre uzar?",
            "tts_question": "Sence Eyfel Kulesi yazın ne kadar uzar? A, bir santimetre. B, on beş santimetre. C, bir buçuk metre. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? TAHMİNİNİ YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Eyfel Kulesi yaz sıcağında kışa göre ne kadar uzuyor?",
            "tts_recap": "Dün sormuştuk. Eyfel Kulesi yaz sıcağında kışa göre ortalama ne kadar uzuyor?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) TAM 15 SANTİMETRE!",
            "tts_reveal": "Doğru cevap B şıkkı! Termal genleşme yüzünden kule yazın tam on beş santimetreye kadar uzuyor.",
            "beats": [
                {
                    "tag": "FİZİK",
                    "headline": "ATOMLAR HIZLANIYOR",
                    "body": "Metal ısındıkça içindeki demir atomları daha hızlı titreşir ve birbirinden uzaklaşır. 300 metrelik boyda bu genleşme tam bir karışa ulaşır.",
                    "tts": "Metal ısındıkça içindeki demir atomları daha hızlı titreşir ve birbirinden uzaklaşır. Üç yüz metrelik boyda bu fark tam on beş santimetreyi bulur.",
                },
                {
                    "tag": "BİLİNMEYEN DETAY",
                    "headline": "GÜNEŞTEN KAÇIYOR!",
                    "body": "Üstelik kule sadece uzamakla kalmaz: Güneşin vurduğu taraf diğer taraftan daha çok genleştiği için kulenin tepesi güneşten uzağa doğru 18 cm eğilir!",
                    "tts": "Üstelik sadece uzamakla kalmaz. Güneşin vurduğu taraf daha çok genleştiği için kulenin tepesi güneşten uzağa doğru on sekiz santimetre eğilir.",
                },
                {
                    "tag": "MÜHENDİSLİK",
                    "headline": "GUSTAVE EIFFEL HESAPLADI",
                    "body": "Güstav Eyfel 1889'da bu esnemeyi önceden hesaplayarak gövdeyi kafes yapıda tasarladı; bu yüzden kule fırtınada bile kırılmadan salınır.",
                    "tts": "Güstav Eyfel bin sekiz yüz seksen dokuzda bu esnemeyi önceden hesapladığı için kule fırtınada bile kırılmadan güvenle salınır.",
                },
            ],
            "tts_outro": "On beş santimetreyi doğru tahmin edenleri görelim! Yarın yeni bir gizem geliyor.",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 07 — OPEN MYSTERY: 1932 Avustralya Büyük Emu Savaşı
    # -------------------------------------------------------------------------
    {
        "id": "emu_war",
        "mode": "open",
        "category": "TUHAF TARİH",
        "title": "ORDUNUN KUŞLARA YENİLDİĞİ SAVAŞ",
        "part1": {
            "hook": "1932 yılında modern bir devletin düzenli ordusu, uçamayan kuşlara karşı savaş ilan etti.",
            "beats": [
                {
                    "tag": "KRİZ",
                    "headline": "20.000 DEV KUŞ",
                    "body": "Batı Avustralya'da 20.000 emu kuşu çiftçilerin buğday tarlalarını istila edip tüm çitleri yıktı. Çiftçiler hükümetten acil ordu desteği istedi.",
                    "tts": "Batı Avustralya'da yirmi bin emu kuşu çiftçilerin buğday tarlalarını istila edip çitleri yıktı. Çiftçiler hükümetten ordu desteği istedi.",
                },
                {
                    "tag": "OPERASYON",
                    "headline": "MAKİNELİ TÜFEKLE PUSU",
                    "body": "Savunma Bakanlığı bölgeye 2 adet Lewis makineli tüfek ve tam 10.000 mermi ile profesyonel askerler gönderdi.",
                    "tts": "Savunma Bakanlığı bölgeye iki adet makineli tüfek ve tam on bin mermiyle profesyonel askerler gönderdi.",
                },
                {
                    "tag": "ŞOK SONUÇ",
                    "headline": "ORDU GERİ ÇEKİLDİ!",
                    "body": "Ancak bir ayın sonunda ordu başarısız olup resmen geri çekildi; hatta komutan raporunda kuşların gerilla taktiği uyguladığını yazdı.",
                    "tts": "Ancak bir ayın sonunda ordu başarısız olup resmen geri çekildi. Komutan raporunda kuşların adeta gerilla taktiği uyguladığını yazdı.",
                },
            ],
            "question": "Sence makineli tüfekli askerler bu kuşları neden yenemedi?",
            "tts_question": "Sence makineli tüfekli düzenli bir ordu, uçamayan bu kuşları neden yenemedi? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE ORDU NEDEN YENİLDİ? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Avustralya ordusu makineli tüfeklerle 20.000 emu kuşunu neden yenemedi?",
            "tts_recap": "Dün sormuştuk. Avustralya ordusu makineli tüfeklerle yirmi bin emu kuşunu neden yenemedi?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "SAATTE 50 KM HIZ + BÖLÜNME TAKTİĞİ!",
            "tts_reveal": "Cevap inanılmaz! Emular saatte elli kilometre hızla koşup her el ateşte küçük gruplara bölündü, hatta tüfek kamyoneti devirdi!",
            "beats": [
                {
                    "tag": "DOĞAL TAKTİK",
                    "headline": "GÖZCÜ KUŞLAR",
                    "body": "Her sürünün başında tehlikeyi izleyen uzun boylu gözcü kuşlar vardı; silah sesi duyulduğu an sürü 10 farklı yöne dağılıyordu.",
                    "tts": "Her sürünün başında tehlikeyi izleyen gözcü kuşlar vardı. Silah sesi duyulduğu an sürü anında on farklı yöne dağılıyordu.",
                },
                {
                    "tag": "TARİHİ FİYASKO",
                    "headline": "KAMYONET KAZA YAPTI",
                    "body": "Askerler makineli tüfeği kamyonete bağlayıp kuşları kovalamaya çalıştı; ama engebeli arazide nişan alamadılar ve bir kuş direksiyonu kilitleyip kamyonu çite çarptırdı!",
                    "tts": "Askerler tüfeği kamyonete bağlayıp kovalamaya çalıştı. Ama engebeli arazide nişan alamadılar ve bir emu kamyoneti çite çarptırdı.",
                },
                {
                    "tag": "RESMİ BİLANÇO",
                    "headline": "9.860 MERMİ HARCANDI",
                    "body": "10.000 mermiye rağmen nüfusun %5'i bile azalmadı. Sorunu yıllar sonra askerler değil, devletin yaptırdığı dev metal çitler çözdü.",
                    "tts": "On bin mermiye rağmen kuşların sayısı neredeyse azalmadı. Sorunu yıllar sonra askerler değil, devletin yaptırdığı dev metal çitler çözdü.",
                },
            ],
            "tts_outro": "Tarihin en garip savaşını beğendin mi? Yarın bambaşka bir gizemle görüşürüz!",
            "cta": "TARİHİN EN GARİP SAVAŞI! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 08 — ABC TRIVIA MYSTERY: Astronotlar Uzayda Neden Boy Atar?
    # -------------------------------------------------------------------------
    {
        "id": "astronaut_height",
        "mode": "abc",
        "category": "UZAY & İNSAN",
        "title": "UZAYDA İNSAN BOYU DEĞİŞİYOR!",
        "part1": {
            "hook": "Uluslararası Uzay İstasyonu'na giden astronotların kıyafetleri birkaç hafta içinde dar gelmeye başlar.",
            "beats": [
                {
                    "tag": "GARİP ETKİ",
                    "headline": "DÜNYA'DAKİ ÖLÇÜ TUTMUYOR",
                    "body": "Nasa astronotları uzayda birkaç ay geçirdikten sonra boyları ölçülür ve herkesin istisnasız uzadığı görülür.",
                    "tts": "Nasa astronotları uzayda birkaç ay geçirdikten sonra boyları ölçülür, ve herkesin istisnasız uzadığı görülür.",
                },
                {
                    "tag": "GERİ DÖNÜŞ",
                    "headline": "KALICI DEĞİL!",
                    "body": "Ancak astronotlar Dünya'ya döndükten birkaç hafta sonra sırt ağrılarıyla birlikte eski boylarına tamamen geri dönerler.",
                    "tts": "Ancak astronotlar Dünya'ya döndükten birkaç hafta sonra eski boylarına tamamen geri dönerler.",
                },
                {
                    "tag": "TAHMİN ET",
                    "headline": "UZAYDA KAÇ CM UZARLAR?",
                    "body": "Yerçekimsiz ortamda bir astronotun boyu ortalama ne kadar uzayabiliyor?",
                    "tts": "Peki yerçekimsiz ortamda bir astronotun boyu ortalama ne kadar uzayabiliyor?",
                },
            ],
            "options": [
                "A) Yaklaşık 0.5 santimetre",
                "B) Yaklaşık 5 santimetre",
                "C) Yaklaşık 15 santimetre",
            ],
            "correct_opt": "B",
            "question": "Sence astronotlar uzayda ortalama kaç santimetre uzar?",
            "tts_question": "Sence astronotlar uzayda kaç santimetre uzar? A, yarım santimetre. B, beş santimetre. C, on beş santimetre. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Astronotlar uzayda ortalama kaç santimetre uzuyor?",
            "tts_recap": "Dün sormuştuk. Astronotlar uzayda yerçekimsiz ortamda kaç santimetre uzuyor?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) TAM 5 SANTİMETRE!",
            "tts_reveal": "Doğru cevap B şıkkı! Yerçekimi olmadığı için omurga diskleri gevşer ve astronotlar tam beş santimetreye kadar uzar.",
            "beats": [
                {
                    "tag": "SEBEBİ NE?",
                    "headline": "OMURGA GENİŞLİYOR",
                    "body": "Dünya'da yerçekimi gün boyu omurganı aşağı bastırır. Uzayda bu baskı kalkınca omurlar arasındaki sıvı dolu diskler sünger gibi şişer.",
                    "tts": "Dünya'da yerçekimi gün boyu omurganı aşağı bastırır. Uzayda bu baskı kalkınca omurlar arasındaki diskler sünger gibi genişler.",
                },
                {
                    "tag": "GİZLİ TEHLİKE",
                    "headline": "KOLTUKLARA SIĞMIYORLAR",
                    "body": "Soyuz uzay kapsülündeki koltuklar kişiye özel kalıpla yapılır; bu yüzden uzayan astronotların Dünya'ya dönüşte sırtları ciddi şekilde zorlanır.",
                    "tts": "Uzay kapsülündeki koltuklar kişiye özel kalıpla yapılır. Bu yüzden beş santimetre uzayan astronotların dönüş yolculuğu oldukça zor geçer.",
                },
                {
                    "tag": "SEN DE UYURKEN UZARSIN",
                    "headline": "SABAHLARI DAHA UZUNSUN!",
                    "body": "Aslında benzer etki sende de olur: Sabah uyandığında omurgan dinlendiği için gece yattığın saate göre yaklaşık 1-2 santimetre daha uzunsun.",
                    "tts": "Aslında benzer etki sende de olur. Sabah uyandığında omurgan gevşediği için, akşam saatlerine göre yaklaşık iki santimetre daha uzunsun.",
                },
            ],
            "tts_outro": "Beş santimetreyi doğru tahmin ettin mi? Yarın yepyeni bir gizemle görüşürüz!",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 09 — OPEN MYSTERY: Mona Lisa'yı Dünyanın En Ünlü Tablosu Yapan Olay
    # -------------------------------------------------------------------------
    {
        "id": "mona_lisa_heist",
        "mode": "open",
        "category": "SANAT & GİZEM",
        "title": "MONA LİSA ASLINDA ÜNLÜ DEĞİLDİ!",
        "part1": {
            "hook": "Yüz yıl öncesine kadar Mona Lisa sıradan, kimsenin önünde kuyruk olmadığı küçük bir tabloydu.",
            "beats": [
                {
                    "tag": "TARİH",
                    "headline": "400 YIL SESSİZCE DURDU",
                    "body": "Leonardo da Vinci'nin 1500'lerde çizdiği tablo, Luvr Müzesi'nde yüzlerce dev eserin arasında neredeyse fark edilmiyordu.",
                    "tts": "Leonardo da Vinci'nin çizdiği bu küçük tablo, Luvr Müzesi'nde yüzlerce dev eserin arasında dört yüz yıl boyunca neredeyse fark edilmiyordu.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "1911 AĞUSTOS SABAHI",
                    "body": "21 Ağustos 1911 sabahı müze görevlileri duvarda sadece dört boş çivi gördü; ama tam 24 saat boyunca kimse alarm bile vermedi!",
                    "tts": "Yirmi bir Ağustos bin dokuz yüz on bir sabahı duvarda sadece dört boş çivi vardı. Ama tam yirmi dört saat boyunca kimse alarm bile vermedi.",
                },
                {
                    "tag": "İPUCU 02",
                    "headline": "BOŞ DUVARI GÖRMEYE GELDİLER",
                    "body": "Olayın ertesi haftası binlerce insan sırf o boş duvarı görmek için müzenin önünde kilometrelerce kuyruk oluşturdu.",
                    "tts": "Olayın ertesi haftası binlerce insan sırf o boş duvarı görmek için müzenin önünde uzun kuyruklar oluşturdu.",
                },
            ],
            "question": "Peki sence Mona Lisa'yı güpegündüz kim ve nasıl çaldı?",
            "tts_question": "Peki sence Mona Lisa'yı güpegündüz müzeden kim ve nasıl çaldı? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE HIRSIZ KİMDİ? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: 1911'de Mona Lisa'yı Louvre'dan güpegündüz kim ve nasıl çaldı?",
            "tts_recap": "Dün sormuştuk. Bin dokuz yüz on birde Mona Lisa'yı Luvr Müzesi'nden kim ve nasıl çaldı?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "MÜZENİN İTALYAN CAMCISI!",
            "tts_reveal": "Cevap inanılmaz derecede basit! Hırsız müzenin eski tamircisi Vinçenzo Perucya'ydı. Beyaz iş önlüğü giyip tabloyu paltosunun altına saklayarak kapıdan çıktı!",
            "beats": [
                {
                    "tag": "GİZLİ ŞÜPHELİ",
                    "headline": "PİCASSO BİLE SORGULANDI",
                    "body": "Polis önce ünlü ressam Pablo Picasso'dan şüphelendi ve sorguya aldı. Oysa gerçek hırsız tabloyu tam 2 yıl boyunca Paris'teki küçük odasında bir bavulun dibinde sakladı.",
                    "tts": "Polis önce ünlü ressam Pablo Picasso'dan şüphelenip onu sorguladı. Oysa gerçek hırsız tabloyu tam iki yıl boyunca odasındaki bir bavulun dibinde sakladı.",
                },
                {
                    "tag": "NEDEN ÇALDI?",
                    "headline": "VATANSEVERLİK SANDI",
                    "body": "Perucya tablonun Napolyon tarafından İtalya'dan çalındığını sanıp 'onu evine döndürmek' istemişti; oysa Da Vinci tabloyu Fransa'ya kendi götürmüştü!",
                    "tts": "Perucya tablonun İtalya'dan çalındığını sanıp onu ülkesine götürmek istemişti. Oysa Da Vinci tabloyu Fransa'ya kendi elleriyle götürmüştü.",
                },
                {
                    "tag": "SONUÇ",
                    "headline": "BİR GECEDE EFSANE OLDU",
                    "body": "Tablo 1913'te İtalya'da bir sanat tüccarına satılmaya çalışılırken yakalandı. Dünya gazeteleri 2 yıl boyunca onu yazdığı için bir anda tarihin en ünlü tablosu oldu.",
                    "tts": "Dünya gazeteleri iki yıl boyunca kayıp tabloyu manşete taşıdığı için, Mona Lisa bulunduğu gün tarihin en ünlü tablosuna dönüştü.",
                },
            ],
            "tts_outro": "Picasso'nun bile sorgulandığını biliyor muydun? Yarın yeni bir gizemde görüşürüz!",
            "cta": "BU DETAYI BİLİYOR MUYDUN? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 10 — ABC TRIVIA MYSTERY: Saat Reklamlarında Saat Neden Hep 10:10?
    # -------------------------------------------------------------------------
    {
        "id": "watch_10_10",
        "mode": "abc",
        "category": "PAZARLAMA & PSİKOLOJİ",
        "title": "SAATLER NEDEN HEP 10:10 GÖSTERİR?",
        "part1": {
            "hook": "Saat mağazalarının vitrinine veya reklamlarına dikkatli bak: neredeyse hepsi aynı saati gösterir.",
            "beats": [
                {
                    "tag": "GİZLİ KURAL",
                    "headline": "10'U 10 GEÇE",
                    "body": "Rolex'ten Casio'ya, Epıl Voç'tan klasik İsviçre saatlerine kadar neredeyse tüm reklam fotoğraflarında saat 10:10'dur.",
                    "tts": "Roleks'ten Epıl Voç'a kadar neredeyse tüm saat reklamlarında akrep ve yelkovan hep onu on geçeyi gösterir.",
                },
                {
                    "tag": "ŞEHİR EFSANESİ",
                    "headline": "TARİHİ BİR OLAY DEĞİL!",
                    "body": "İnternette bunun Lincoln'ün ölüm saati veya Hiroşima saati olduğu söylenir ama bunların hiçbiri doğru değildir.",
                    "tts": "İnternette bunun tarihi bir ölüm ya da savaş saati olduğu söylenir, ama bunların hiçbiri doğru değildir.",
                },
                {
                    "tag": "PAZARLAMA SIRRI",
                    "headline": "BİLİNÇALTI ETKİSİ",
                    "body": "Bilimsel deneyler, saat 10:10 pozisyonundayken insanların o saati satın alma isteğinin ölçülür biçimde arttığını kanıtladı.",
                    "tts": "Bilimsel deneyler, saat onu on geçe durduğunda insanların o saati satın alma isteğinin arttığını kanıtladı.",
                },
            ],
            "options": [
                "A) Pil ömrünü en az harcayan mekanik açı olması",
                "B) Gülen yüz oluşturup markanın logosunu çerçevelemesi",
                "C) Fotoğraf stüdyosunda gölge düşmesini engellemesi",
            ],
            "correct_opt": "B",
            "question": "Sence tüm saat markalarının 10:10 seçmesinin gerçek sebebi hangisi?",
            "tts_question": "Sence markaların onu on geçeyi seçmesinin gerçek sebebi hangisi? A, pil ömrü. B, gülen yüz ve logo çerçevesi. C, stüdyo gölgesi. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Tüm saat reklamlarında saat neden hep 10:10'u gösterir?",
            "tts_recap": "Dün sormuştuk. Neredeyse tüm saat reklamlarında saat neden hep onu on geçeyi gösterir?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) GÜLEN YÜZ & LOGO ÇERÇEVESİ!",
            "tts_reveal": "Doğru cevap B şıkkı! Onu on geçe açısı insan beynine bilinçaltında gülen bir yüz hissi verir ve tam ortadaki marka logosunu çerçeveler.",
            "beats": [
                {
                    "tag": "NÖRO-PAZARLAMA",
                    "headline": "8:20 ÜZGÜN HİSSETTİRİYOR",
                    "body": "2017'de yapılan psikoloji deneyinde saat 8:20'ye ayarlandığında (aşağı bakan üzgün surat) katılımcılar saati daha az beğendi; 10:10'da ise pozitif hisler arttı.",
                    "tts": "Yapılan psikoloji deneyinde saat sekizi yirmi geçe üzgün surat gibi durduğunda insanlar saati daha az beğendi. Onu on geçede ise pozitif duygular arttı.",
                },
                {
                    "tag": "GÖRSEL SİMETRİ",
                    "headline": "HİÇBİR DETAYI KAPATMAZ",
                    "body": "Bu açıda akrep ve yelkovan ne üstteki marka logosunu, ne sağdaki tarih penceresini, ne de alttaki kronograf göstergelerini kapatır.",
                    "tts": "Bu açıda akrep ve yelkovan ne üstteki marka logosunu, ne sağdaki tarih penceresini ne de alt göstergeleri kapatır.",
                },
                {
                    "tag": "APPLE DETAYI",
                    "headline": "APPLE NEDEN 9:41?",
                    "body": "Peki Apple Ayfon reklamlarında saat neden hep 9:41? Çünkü Stiv Cabs ilk Ayfon'u 2007'de tam sabah 09:41'de sahnede tanıtmıştı!",
                    "tts": "Peki Ayfon reklamlarında saat neden hep dokuz kırk bir? Çünkü Stiv Cabs ilk Ayfon'u iki bin yedide tam dokuz kırk birde sahnede tanıtmıştı.",
                },
            ],
            "tts_outro": "Hem 10:10 hem 9:41 sırrını artık biliyorsun! Yarın yeni bir gizemde görüşürüz.",
            "cta": "9:41 DETAYINI BİLİYOR MUYDUN? YARIN YENİ SORU",
        },
    },

    # -------------------------------------------------------------------------
    # 11 — OPEN MYSTERY: Pasifik'teki Nokta Nemo (Dünyanın En Issız Yeri)
    # -------------------------------------------------------------------------
    {
        "id": "point_nemo",
        "mode": "open",
        "category": "COĞRAFYA & UZAY",
        "title": "DÜNYANIN EN ISSIZ NOKTASI",
        "part1": {
            "hook": "Dünya üzerinde öyle bir okyanus noktası var ki, oradayken sana en yakın insanlar Dünya'da bile değil.",
            "beats": [
                {
                    "tag": "KONUM",
                    "headline": "NOKTA NEMO",
                    "body": "Güney Pasifik'teki bu nokta, etrafındaki en yakın kara parçasına tam 2.688 kilometre uzaklıkta.",
                    "tts": "Güney Pasifik'teki Nokta Nemo, etrafındaki en yakın kara parçasına tam iki bin altı yüz seksen sekiz kilometre uzaklıkta.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "BALIĞA BİLE NADİR RASTLANIR",
                    "body": "Akıntılar besin getirmediği için burada ne ticaret gemisi geçer ne de doğru düzgün deniz canlısı yaşar.",
                    "tts": "Akıntılar besin getirmediği için burada ne ticaret gemisi geçer, ne de doğru düzgün deniz canlısı yaşar.",
                },
                {
                    "tag": "İPUCU 02",
                    "headline": "EN YAKIN KOMŞU 400 KM!",
                    "body": "Burası o kadar ıssız ki, tam tependen geçtikleri an sana en yakın insanlar 400 kilometre yukarıdaki astronotlar olur.",
                    "tts": "Burası o kadar ıssız ki, tam tependen geçtikleri an sana en yakın insanlar dört yüz kilometre yukarıdaki astronotlar olur.",
                },
            ],
            "question": "Peki sence dünya devletleri bu ıssız okyanus dibini ne için kullanıyor?",
            "tts_question": "Peki sence dünya devletleri ve Nasa bu ıssız okyanus dibini gizlice ne için kullanıyor? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE ORASI NE MEZARLIĞI? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Dünya devletleri en ıssız yer olan Nokta Nemo'nun dibini ne için kullanıyor?",
            "tts_recap": "Dün sormuştuk. Dünya devletleri dünyanın en ıssız yeri olan Nokta Nemo'yu ne için kullanıyor?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "UZAY ARACI MEZARLIĞI!",
            "tts_reveal": "Cevap bilim kurgu gibi! Nokta Nemo, görevini bitiren uyduların ve uzay istasyonlarının kontrollü olarak düşürüldüğü resmi uzay mezarlığı!",
            "beats": [
                {
                    "tag": "DERİNLERDE NE VAR?",
                    "headline": "300'DEN FAZLA UZAY ARACI",
                    "body": "1971'den beri Rusya'nın efsane Mir Uzay İstasyonu dahil 300'den fazla roket, uydu ve kargo kapsülü 4 km derinlikteki bu bölgeye gömüldü.",
                    "tts": "Bin dokuz yüz yetmiş birden beri Rusya'nın Mir Uzay İstasyonu dahil üç yüzden fazla uydu ve roket dört kilometre derinlikteki bu bölgeye gömüldü.",
                },
                {
                    "tag": "GELECEK PLANI",
                    "headline": "SIRADAKİ DEV: ISS!",
                    "body": "NASA, 2030 yılında görev ömrü dolacak olan 420 tonluk Uluslararası Uzay İstasyonu'nu da tam bu noktaya düşürmeyi planlıyor.",
                    "tts": "Nasa iki bin otuz yılında görev ömrü dolacak olan dev Uluslararası Uzay İstasyonu'nu da tam bu noktaya düşürmeyi planlıyor.",
                },
                {
                    "tag": "GİZEMLİ SES",
                    "headline": "1997'DEKİ 'BLOOP' SESİ",
                    "body": "Üstelik 1997'de buranın yakınında 5.000 km öteden duyulan dev bir ses kaydedildi; yıllarca deniz canavarı sanılan sesin dev bir buzul kırılması olduğu anlaşıldı.",
                    "tts": "Üstelik doksan yedide burada beş bin kilometre öteden duyulan gizemli bir ses kaydedildi. Yıllarca canavar sanılan sesin dev bir buzul kırılması olduğu anlaşıldı.",
                },
            ],
            "tts_outro": "Uzay mezarlığını doğru tahmin edebildin mi? Yarın yepyeni bir gizem geliyor!",
            "cta": "DOĞRU TAHMİN ETTİN Mİ? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 12 — ABC TRIVIA MYSTERY: Antarktika'da Kan Şelalesi
    # -------------------------------------------------------------------------
    {
        "id": "blood_falls",
        "mode": "abc",
        "category": "DOĞA GİZEMİ",
        "title": "ANTARKTİKA'DAKİ KAN ŞELALESİ",
        "part1": {
            "hook": "Antarktika'nın bembeyaz buzullarından tam beş katlı bina yüksekliğinde kıpkırmızı bir şelale akıyor.",
            "beats": [
                {
                    "tag": "KEŞİF",
                    "headline": "1911'DE BULUNDU",
                    "body": "İlk kaşifler beyaz buzulun içinden fışkıran kıpkırmızı sıvıyı görünce gözlerine inanamayıp buraya 'Kan Şelalesi' adını verdi.",
                    "tts": "İlk kaşifler bembeyaz buzulun içinden fışkıran kıpkırmızı sıvıyı görünce buraya Kan Şelalesi adını verdi.",
                },
                {
                    "tag": "İMKANSIZ DETAY",
                    "headline": "EKSİ 17 DERECEDE DONMUYOR!",
                    "body": "Bölgede hava sıcaklığı eksi 17 derece olmasına rağmen bu kırmızı su asla donmadan akmaya devam ediyor.",
                    "tts": "Bölgede hava eksi on yedi derece olmasına rağmen, bu kırmızı su asla donmadan akmaya devam ediyor.",
                },
                {
                    "tag": "YÜZYILLIK SORU",
                    "headline": "BU RENK NEREDEN GELİYOR?",
                    "body": "Bilim insanları 2017 yılında radarlarla buzulun altına baktı ve bu kıpkırmızı rengin gerçek kaynağını sonunda buldu.",
                    "tts": "Bilim insanları iki bin on yedide radarlarla buzulun altına baktı ve bu kıpkırmızı rengin gerçek kaynağını sonunda buldu.",
                },
            ],
            "options": [
                "A) Buzulun içindeki kırmızı mikro yosunlar",
                "B) Oksijenle temas edince paslanan demir zengini tuzlu su",
                "C) Buzulun altındaki aktif volkanik mineraller",
            ],
            "correct_opt": "B",
            "question": "Sence Antarktika'daki Kan Şelalesi neden kıpkırmızı akıyor?",
            "tts_question": "Sence Kan Şelalesi neden kıpkırmızı akıyor? A, kırmızı yosunlar. B, paslanan demir zengini tuzlu su. C, aktif volkanlar. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Antarktika'daki beyaz buzuldan neden kıpkırmızı şelale akıyor?",
            "tts_recap": "Dün sormuştuk. Antarktika'nın bembeyaz buzulundan neden kıpkırmızı bir şelale akıyor?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) PASLANAN DEMİRLİ TUZLU SU!",
            "tts_reveal": "Doğru cevap B şıkkı! Buzulun altında milyonlarca yıldır hapis kalmış aşırı tuzlu ve demir dolu bir yeraltı gölü var!",
            "beats": [
                {
                    "tag": "KİMYA MUCİZESİ",
                    "headline": "HAVAYA ÇIKINCA PASLANIYOR",
                    "body": "Bu su yerin altında aslında tamamen şeffaf; ama dışarı çıkıp oksijenle temas ettiği saniyede içindeki demir paslanıp kıpkırmızı oluyor.",
                    "tts": "Bu su yerin altında aslında tamamen şeffaf. Ama dışarı çıkıp oksijenle temas ettiği anda içindeki demir paslanıp kıpkırmızı oluyor.",
                },
                {
                    "tag": "NEDEN DONMUYOR?",
                    "headline": "DENİZDEN 3 KAT TUZLU",
                    "body": "Su normal okyanustan tam 3 kat daha tuzlu olduğu için eksi 17 derecede bile donmadan buzul çatlaklarından sızabiliyor.",
                    "tts": "Su normal okyanustan üç kat daha tuzlu olduğu için eksi on yedi derecede bile donmadan akabiliyor.",
                },
                {
                    "tag": "NASA'YI HEYECANLANDIRAN BULGU",
                    "headline": "MARS İÇİN KANIT!",
                    "body": "En çılgın kısım: Işık ve oksijen olmayan o karanlık gölde 2 milyon yıldır yaşayan mikroplar bulundu. Nasa bunun Mars ve Europa'da yaşam olabileceğine kanıt olduğunu söylüyor!",
                    "tts": "En çılgın kısım ise şu. Işık ve oksijen olmayan o gölde iki milyon yıldır yaşayan mikroplar bulundu. Nasa bunun uzayda yaşam kanıtı olabileceğini söylüyor.",
                },
            ],
            "tts_outro": "B şıkkını doğru tahmin edebildin mi? Yarın yepyeni bir gizemle görüşürüz!",
            "cta": "MARS BAĞLANTISINI BİLİYOR MUYDUN? YARIN YENİ SORU",
        },
    },

    # -------------------------------------------------------------------------
    # 13 — OPEN MYSTERY: 1908'de Sibirya'da 80 Milyon Ağacı Deviren Patlama (Tunguska)
    # -------------------------------------------------------------------------
    {
        "id": "tunguska_1908",
        "mode": "open",
        "category": "UZAY & TARİH",
        "title": "KRATERSİZ DEV PATLAMA",
        "part1": {
            "hook": "1908 sabahı Sibirya'da Hiroşima'nın bin katı gücünde bir patlama oldu ama yerde tek bir krater bile yoktu.",
            "beats": [
                {
                    "tag": "FELAKET",
                    "headline": "80 MİLYON AĞAÇ DEVİRDİ",
                    "body": "30 Haziran 1908'de gökyüzünde güneşten parlak bir alev topu belirdi ve saniyeler içinde 2.000 kilometrekarelik ormanı kibrit çöpü gibi dümdüz etti.",
                    "tts": "Otuz Haziran bin dokuz yüz sekizde gökyüzünde güneşten parlak bir alev topu belirdi, ve saniyeler içinde seksen milyon ağacı kibrit çöpü gibi devirdi.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "LONDRA'DA GECE AYDINLANDI",
                    "body": "Patlamanın şok dalgası Dünya'nın etrafını iki kez dolaştı; binlerce kilometre ötedeki Avrupa şehirlerinde insanlar gece yarısı ışıksız gazete okuyabildi.",
                    "tts": "Şok dalgası Dünya'nın etrafını iki kez dolaştı. Binlerce kilometre ötedeki Avrupa şehirlerinde insanlar gece yarısı lamba yakmadan gazete okuyabildi.",
                },
                {
                    "tag": "GİZEM",
                    "headline": "MERKEZDE AĞAÇLAR DİK DURUYORDU!",
                    "body": "Yıllar sonra bölgeye ulaşan bilim insanları şoka girdi: Ne dev bir meteor çukuru vardı, ne de göktaşı parçası — üstelik tam merkezdeki ağaçlar dik duruyordu!",
                    "tts": "Yıllar sonra bölgeye ulaşan bilim insanları şoka girdi. Ne bir meteor krateri vardı ne de taş parçası. Üstelik tam merkezdeki ağaçlar dimdik ayaktaydı!",
                },
            ],
            "question": "Peki sence krater bırakmadan 80 milyon ağacı deviren şey neydi?",
            "tts_question": "Peki sence yerde tek bir krater bile bırakmadan seksen milyon ağacı deviren bu gizemli olay neydi? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE NE PATLADI? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: 1908 Sibirya'da krater bırakmadan 80 milyon ağacı ne devirdi?",
            "tts_recap": "Dün sormuştuk. Bin dokuz yüz sekizde Sibirya'da krater bırakmadan seksen milyon ağacı ne devirdi?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "HAVADA PATLAYAN DEV ASTEROİT!",
            "tts_reveal": "Cevap nefes kesici! Yaklaşık elli metrelik bir asteroit yere hiç çarpmadan, yerden sekiz kilometre yukarıda atmosfer basıncıyla havada buharlaşıp patladı!",
            "beats": [
                {
                    "tag": "FİZİK AÇIKLAMASI",
                    "headline": "MERKEZDEKİ AĞAÇLAR NEDEN DİK?",
                    "body": "Şok dalgası tam tepeden dikey olarak aşağı indiği için merkezdeki ağaçların sadece dallarını kopardı; gövdeleri telefon direği gibi ayakta kaldı, etraftakilerse dışa yattı.",
                    "tts": "Şok dalgası tam tepeden dikey indiği için merkezdeki ağaçların sadece dallarını sıyırdı. Gövdeler ayakta kalırken etraftaki milyonlarca ağaç dışa doğru yattı.",
                },
                {
                    "tag": "KIL PAYI KURTULUŞ",
                    "headline": "4 SAAT GEÇ GELSEYSİ...",
                    "body": "Dünya'nın dönüş hızı hesaplandığında, bu asteroit sadece 4 saat 47 dakika geç gelseydi doğrudan St. Petersburg şehrini haritadan silecekti!",
                    "tts": "Hesaplara göre bu asteroit sadece dört saat kırk yedi dakika geç gelseydi, doğrudan büyük bir şehri haritadan silecekti.",
                },
                {
                    "tag": "BUGÜN",
                    "headline": "NASA BU YÜZDEN İZLİYOR",
                    "body": "Tarihe Tunguska Olayı olarak geçen bu gün, bugün Birleşmiş Milletler tarafından her yıl 30 Haziran 'Dünya Asteroit Günü' olarak anılıyor.",
                    "tts": "Tarihe Tunguska Olayı olarak geçen bu gün, bugün her yıl otuz Haziran Dünya Asteroit Günü olarak anılıyor.",
                },
            ],
            "tts_outro": "Havada patlayan asteroiti doğru tahmin edebildin mi? Yarın yepyeni bir gizem geliyor!",
            "cta": "DOĞRU TAHMİN ETTİN Mİ? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 14 — ABC TRIVIA MYSTERY: Dünyanın En Eski İmzalanmış Şikayet Mektubu
    # -------------------------------------------------------------------------
    {
        "id": "ea_nasir_tablet",
        "mode": "abc",
        "category": "ANTİK TARİH",
        "title": "3.750 YILLIK İLK MÜŞTERİ ŞİKAYETİ",
        "part1": {
            "hook": "İnsanlık tarihinin bilinen en eski müşteri şikayeti bundan tam 3.750 yıl önce kil tablete yazıldı.",
            "beats": [
                {
                    "tag": "KEŞİF",
                    "headline": "ANTİK MEZOPOTAMYA",
                    "body": "Arkeologlar bugünkü Irak topraklarındaki antik Ur kentinde bir evin kalıntılarını kazarken özenle saklanmış bir kil tablet buldu.",
                    "tts": "Arkeologlar antik Ur kentinde bir evin kalıntılarını kazarken, özenle saklanmış bir çivi yazısı kil tableti buldu.",
                },
                {
                    "tag": "ÖFKELİ MÜŞTERİ",
                    "headline": "NANNİ'DEN EA-NASİR'E",
                    "body": "Nanni adlı bir adam, Ea-nasir adlı tüccara uzun ve zehir zemberek bir sitem mektubu yazıp 'Beni nasıl böyle küçümsersin!' diye kızıyordu.",
                    "tts": "Nanni adlı bir müşteri, Ea nasir adlı tüccara zehir zemberek bir sitem mektubu yazıp beni nasıl böyle kandırırsın diye kızıyordu.",
                },
                {
                    "tag": "SORU",
                    "headline": "NE SATIN ALMIŞTI?",
                    "body": "Üstelik bu antik tüccarın evinde başka öfkeli müşterilerden gelen bir oda dolusu şikayet tableti daha çıktı!",
                    "tts": "Üstelik bu tüccarın evinde başka öfkeli müşterilerden gelen bir oda dolusu şikayet tableti daha çıktı.",
                },
            ],
            "options": [
                "A) Çürük hurma ve şarap fıçıları",
                "B) Kalitesiz bakır külçeleri",
                "C) Yırtık yün halılar",
            ],
            "correct_opt": "B",
            "question": "Sence 3.750 yıl önceki bu ilk müşteri şikayeti ne hakkındaydı?",
            "tts_question": "Sence insanlık tarihinin ilk müşteri şikayeti ne hakkındaydı? A, çürük hurma. B, kalitesiz bakır külçeleri. C, yırtık halılar. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: 3.750 yıl önceki tarihin ilk müşteri şikayeti ne hakkındaydı?",
            "tts_recap": "Dün sormuştuk. Üç bin yedi yüz elli yıl önceki tarihin ilk müşteri şikayeti ne hakkındaydı?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) KALİTESİZ BAKIR KÜLÇELERİ!",
            "tts_reveal": "Doğru cevap B şıkkı! Tüccar Ea nasir, müşterisine birinci sınıf bakır sözü verip kalitesiz hurda bakır yollamıştı.",
            "beats": [
                {
                    "tag": "TABLETTE NE YAZIYOR?",
                    "headline": "'ALMAK İSTERSEN AL, YOKSA GİT!'",
                    "body": "Nanni'nin mektubuna göre tüccar, elçinin önüne kötü bakırları koyup 'İstiyorsan al, istemiyorsan git' diyerek parasını iade etmemişti.",
                    "tts": "Mektuba göre tüccar elçinin önüne kalitesiz bakırları koyup istiyorsan al istemiyorsan git diyerek parasını geri vermemişti.",
                },
                {
                    "tag": "EN KOMİK DETAY",
                    "headline": "ŞİKAYET KOLEKSİYONCUSU",
                    "body": "Ea-nasir'in evi bir yangında kül olunca kil tabletler fırınlanıp taşa dönüştü; böylece tarihin en kötü esnafı tüm şikayetleriyle 4 bin yıl sonraya kaldı!",
                    "tts": "Ea nasir'in evi bir yangında yanınca o kil tabletler fırınlanıp taşa dönüştü. Böylece tarihin en kötü esnafı tüm şikayetleriyle dört bin yıl sonraya kaldı.",
                },
                {
                    "tag": "BUGÜN NEREDE?",
                    "headline": "BRITISH MUSEUM'DA SERGİLENİYOR",
                    "body": "İnternetin en sevilen tarih esprisine dönüşen bu kil tablet, bugün Londra'daki Britiş Müzyım'da Guinness rekorlu eser olarak sergileniyor.",
                    "tts": "Bugün bu kil tablet Londra'daki Britiş Müzyım'da dünyanın en eski müşteri şikayeti olarak sergileniyor.",
                },
            ],
            "tts_outro": "B şıkkını doğru tahmin edenleri tebrik ediyorum! Yarın yeni bir gizemde görüşürüz.",
            "cta": "3.750 YILLIK KÖTÜ ESNAF! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 15 — OPEN MYSTERY: Neden Rüyalarımızı Uyandıktan Dakikalar Sonra Unuturuz?
    # -------------------------------------------------------------------------
    {
        "id": "forget_dreams",
        "mode": "open",
        "category": "BEYİN & PSİKOLOJİ",
        "title": "RÜYALAR NEDEN 5 DAKİKADA SİLİNİR?",
        "part1": {
            "hook": "Gece saatlerce film gibi rüya görüyorsun ama sabah gözünü açınca 5 dakika içinde %90'ı siliniyor.",
            "beats": [
                {
                    "tag": "GERÇEK",
                    "headline": "HER GECE 4-6 RÜYA",
                    "body": "Rüya görmediğini sanan insanlar bile aslında her gece yaklaşık 2 saat boyunca, 4 ile 6 arası farklı rüya görür.",
                    "tts": "Rüya görmediğini sanan insanlar bile aslında her gece yaklaşık iki saat boyunca, dört ile altı arası farklı rüya görür.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "UYANIRKEN ÇOK NETTİR",
                    "body": "Alarm çaldığı ilk 10 saniye her sahneyi hatırlarsın; ama yataktan kalkıp yüzünü yıkayana kadar hikaye buharlaşır.",
                    "tts": "Alarm çaldığı ilk on saniye her sahneyi hatırlarsın. Ama yataktan kalkıp yüzünü yıkayana kadar tüm hikaye buharlaşır.",
                },
                {
                    "tag": "İPUCU 02",
                    "headline": "BEYİN BİLEREK YAPIYOR!",
                    "body": "Nörobilimciler bunun bir hafıza arızası olmadığını, beynin uyku sırasında belirli bir mekanizmayı özellikle kapattığını keşfetti.",
                    "tts": "Nörobilimciler bunun bir hafıza arızası olmadığını, beynin uyku sırasında belirli bir sistemi bilerek kapattığını keşfetti.",
                },
            ],
            "question": "Peki sence beynimiz rüyaları sabah neden kasıtlı olarak siliyor?",
            "tts_question": "Peki sence beynimiz gördüğümüz rüyaları sabah neden kasıtlı olarak siliyor? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE BEYİN NEDEN SİLİYOR? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Beynimiz gördüğümüz rüyaları uyandıktan dakikalar sonra neden siler?",
            "tts_recap": "Dün sormuştuk. Beynimiz her gece gördüğümüz rüyaları sabah neden dakikalar içinde siler?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "GERÇEKLE RÜYA KARIŞMASIN DİYE!",
            "tts_reveal": "Cevap büyüleyici! REM uykusunda hafızayı kalıcı diske kaydeden kimyasal kapatılır. Çünkü rüyalar kaydedilseydi, gerçek anılarınla karışıp aklını yitirirdin!",
            "beats": [
                {
                    "tag": "NÖROBİLİM",
                    "headline": "KAYIT TUŞU KAPALI",
                    "body": "Rüya görürken beyindeki norepinefrin hormonu neredeyse sıfıra iner. Bu yüzden hipokampus rüyayı uzun süreli belleğe yazamaz.",
                    "tts": "Rüya görürken hafıza kaydını tetikleyen kimyasal neredeyse sıfıra iner. Bu yüzden beynin rüyayı uzun süreli belleğe yazmaz.",
                },
                {
                    "tag": "EVRİMSEL KORUMA",
                    "headline": "ANILARINI KORUYOR",
                    "body": "Eğer dün gece uçtuğunu veya biriyle kavga ettiğini gerçek bir anı gibi hatırlasaydın, hayatta kalma kararların bozulurdu.",
                    "tts": "Eğer dün gece uçtuğunu ya da biriyle kavga ettiğini gerçek bir anı gibi hatırlasaydın, gerçeklik algın tamamen bozulurdu.",
                },
                {
                    "tag": "HATIRLAMA HİLESİ",
                    "headline": "İLK 90 SANİYE ALTIN KURAL",
                    "body": "Rüyanı hatırlamak istiyorsan uyandığında hiç kıpırdamadan 30 saniye sahneyi zihninde tekrar et ve hemen not al; beyin o zaman kayda başlar.",
                    "tts": "Rüyanı hatırlamak istiyorsan uyandığında hiç kıpırdamadan otuz saniye sahneyi zihninde tekrar et. Beyin o zaman kayda geçer.",
                },
            ],
            "tts_outro": "Rüyalarını genellikle hatırlayanlardan mısın? Yorumlara yaz, yarın yeni gizem!",
            "cta": "RÜYALARINI HATIRLAR MISIN? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 16 — ABC TRIVIA MYSTERY: Dünyanın En Kısa Savaşı Kaç Dakika Sürdü?
    # -------------------------------------------------------------------------
    {
        "id": "shortest_war",
        "mode": "abc",
        "category": "TARİH REKORU",
        "title": "TARİHİN EN KISA SAVAŞI",
        "part1": {
            "hook": "1896 yılında iki ülke arasında resmi savaş ilan edildi ve çay demlenmeden barış imzalandı.",
            "beats": [
                {
                    "tag": "YER & TARİH",
                    "headline": "27 AĞUSTOS 1896",
                    "body": "Britanya İmparatorluğu ile Doğu Afrika'daki Zanzibar Sultanlığı arasında taht krizi patlak verdi.",
                    "tts": "Yirmi yedi Ağustos bin sekiz yüz doksan altıda, Britanya İmparatorluğu ile Zanzibar Sultanlığı arasında taht krizi çıktı.",
                },
                {
                    "tag": "ÜLTİMATOM",
                    "headline": "SAAT 09:00'DA SÜRE DOLDU",
                    "body": "İngiliz savaş gemileri limana demirleyip yeni sultana sabah dokuza kadar sarayı terk etmesini bildirdi; sultan reddedip 09:00'da savaş başladı.",
                    "tts": "İngiliz savaş gemileri limana demirleyip sultana sabah dokuza kadar süre verdi. Sultan reddedince tam dokuzda savaş başladı.",
                },
                {
                    "tag": "REKOR",
                    "headline": "BİR DİZİ BÖLÜMÜNDEN KISA",
                    "body": "İngiliz gemileri ateşe başladı ve ahşap saray alev alınca bayrak indirildi. Savaş tarihe Guinness rekoru olarak geçti.",
                    "tts": "İngiliz gemileri ateşe başladı ve saraydaki bayrak çok kısa sürede indirildi. Bu savaş tarihe rekor olarak geçti.",
                },
            ],
            "options": [
                "A) 38 dakika",
                "B) 4 saat",
                "C) 2 gün",
            ],
            "correct_opt": "A",
            "question": "Sence insanlık tarihinin en kısa resmi savaşı tam ne kadar sürdü?",
            "tts_question": "Sence tarihin en kısa resmi savaşı ne kadar sürdü? A, otuz sekiz dakika. B, dört saat. C, iki gün. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: 1896'daki İngiltere–Zanzibar Savaşı tam ne kadar sürdü?",
            "tts_recap": "Dün sormuştuk. Bin sekiz yüz doksan altıda İngiltere ve Zanzibar arasındaki savaş tam ne kadar sürdü?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "A) SADECE 38 DAKİKA!",
            "tts_reveal": "Doğru cevap A şıkkı! Savaş sabah dokuz sıfır ikide başladı ve dokuz kırkta bitti. Toplam sadece otuz sekiz dakika!",
            "beats": [
                {
                    "tag": "ORANTISIZ GÜÇ",
                    "headline": "500'E KARŞI 1 YARALI",
                    "body": "Zanzibar'ın tek ahşap savaş yatı iki dakikada battı; 500 savunmacı zarar görürken İngiliz tarafında yalnızca tek bir denizci hafif yaralandı.",
                    "tts": "Zanzibar'ın tek ahşap gemisi iki dakikada battı. İngiliz tarafında ise yalnızca bir denizci hafif yaralandı.",
                },
                {
                    "tag": "GARİP KAÇIŞ",
                    "headline": "ALMAN KONSOLOSLUĞUNA SIĞINDI",
                    "body": "Sultan Halid, sarayın arka kapısından kaçıp Alman Konsolosluğu'na sığındı. İngilizler binaya giremediği için tam 20 yıl sürgünde yaşadı.",
                    "tts": "Sultan Halid arka kapıdan kaçıp Alman Konsolosluğu'na sığındı ve yıllarca sürgünde yaşadı.",
                },
                {
                    "tag": "EN İLGİNÇ FATURA",
                    "headline": "MERMİ PARASINI ÖDETTİLER!",
                    "body": "Savaştan sonra İngiltere, Zanzibar hükümetine o 38 dakikada sıktığı top mermilerinin faturasını bile ödetti.",
                    "tts": "En ilginci ise şu. Savaştan sonra İngiltere, o otuz sekiz dakikada sıktığı top mermilerinin parasını bile Zanzibar'a ödetti.",
                },
            ],
            "tts_outro": "Otuz sekiz dakikayı doğru bildin mi? Yarın yepyeni bir gizem seni bekliyor!",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 17 — OPEN MYSTERY: Uzayda Metal Parçaların Kaynak Yapmadan Birbirine Yapışması
    # -------------------------------------------------------------------------
    {
        "id": "cold_welding",
        "mode": "open",
        "category": "UZAY FİZİĞİ",
        "title": "UZAYDA METALLER NEDEN KAYNAR?",
        "part1": {
            "hook": "Uzayda iki temiz metal parçayı birbirine sadece dokundurursan, onları bir daha asla ayıramazsın.",
            "beats": [
                {
                    "tag": "TUHAF OLAY",
                    "headline": "ATEŞ YOK, YAPIŞTIRICI YOK",
                    "body": "Ne kaynak makinesi, ne sıcaklık, ne de mıknatıs var. İki aynı cins metal uzay boşluğunda birbirine değdiği an tek parçaya dönüşür.",
                    "tts": "Ne kaynak makinesi, ne sıcaklık, ne de mıknatıs var. İki aynı metal uzay boşluğunda birbirine değdiği an tek parçaya dönüşür.",
                },
                {
                    "tag": "GERÇEK KRİZ",
                    "headline": "GALİLEO UYDUSU KİLİTLENDİ",
                    "body": "1991'de Nasa'nın Jüpiter'e yolladığı Galileo uzay aracının ana anteni uzayda açılmadı çünkü metal menteşeleri birbirine kaynamıştı!",
                    "tts": "Doksan birde Nasa'nın Jüpiter'e yolladığı Galileo aracının ana anteni açılmadı, çünkü metal parçaları uzayda birbirine kaynamıştı.",
                },
                {
                    "tag": "SORU",
                    "headline": "DÜNYA'DA NEDEN OLMUYOR?",
                    "body": "Aynı iki metali odanda birbirine vurduğunda hiçbir şey olmazken, uzay boşluğunda anında tek parça haline gelirler.",
                    "tts": "Aynı iki metali Dünya'da birbirine dokundurduğunda hiçbir şey olmazken, uzay boşluğunda anında tek parça haline gelirler.",
                },
            ],
            "question": "Peki sence Dünya'da metallerin yapışmasını engelleyen görünmez şey ne?",
            "tts_question": "Peki sence Dünya'da metallerin birbirine yapışmasını engelleyen o görünmez kalkan ne? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "SENCE NEDEN UZAYDA YAPIŞIR? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Uzayda iki metal değdiği an kaynarken Dünya'da bunu ne engelliyor?",
            "tts_recap": "Dün sormuştuk. Uzayda iki metal değdiği an kaynarken Dünya'da bunu ne engelliyor?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "HAVA VE MİKRO OKSİT TABAKASI!",
            "tts_reveal": "Cevap akıl almaz! Buna soğuk kaynak denir. Dünya'da metallerin üstünü hava ve incecik bir oksit zarı kaplar; uzayda hava olmadığı için atomlar hangi metalin hangisi olduğunu anlayamaz!",
            "beats": [
                {
                    "tag": "ATOMİK SEVİYE",
                    "headline": "ATOMLAR AYRI OLDUĞUNU BİLMİYOR",
                    "body": "Arada tek bir hava molekülü bile kalmayınca, iki metalin serbest elektronları anında karşılıklı bağ kurar ve atomlar tek bir blok olduklarını sanır.",
                    "tts": "Arada tek bir hava molekülü bile kalmayınca, iki metalin elektronları anında bağ kurar ve atomlar tek bir parça olduklarını sanır.",
                },
                {
                    "tag": "UZAY MÜHENDİSLİĞİ",
                    "headline": "ASTRONOT ALETLERİ ÖZEL KAPLI",
                    "body": "Bu yüzden uzay yürüyüşünde kullanılan İngiliz anahtarları, vidalar ve uydu menteşeleri özellikle farklı alaşımlarla veya seramikle kaplanır.",
                    "tts": "Bu yüzden uzay yürüyüşünde kullanılan aletler ve uydu menteşeleri birbirine kaynamasın diye özel seramikle kaplanır.",
                },
                {
                    "tag": "GALİLEO'NUN SONU",
                    "headline": "YEDEK ANTEN KURTARDI",
                    "body": "Galileo'nun ana anteni asla açılamadı ama Nasa mühendisleri yazılımı baştan yazıp küçücük yedek antenle Jüpiter'den tarihi fotoğraflar çekmeyi başardı.",
                    "tts": "Galileo'nun ana anteni asla açılamadı, ama Nasa mühendisleri küçücük yedek antenle bile Jüpiter'den tarihi fotoğraflar çekmeyi başardı.",
                },
            ],
            "tts_outro": "Soğuk kaynak olayını ilk kez mi duydun? Yorumlara yaz, yarın yeni gizem!",
            "cta": "SOĞUK KAYNAĞI BİLİYOR MUYDUN? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 18 — ABC TRIVIA MYSTERY: Dünyada En Çok Saat Dilimine Sahip Ülke Hangisi?
    # -------------------------------------------------------------------------
    {
        "id": "most_timezones",
        "mode": "abc",
        "category": "COĞRAFYA ŞAŞIRTMACASI",
        "title": "EN ÇOK SAAT DİLİMİ HANGİ ÜLKEDE?",
        "part1": {
            "hook": "Dünyada en fazla saat dilimine sahip ülke sandığın dev ülkelerden biri değil!",
            "beats": [
                {
                    "tag": "İLK AKLA GELEN",
                    "headline": "RUSYA 11 SAAT DİLİMİ",
                    "body": "Haritaya baktığında dünyanın en geniş ülkesi Rusya tam 11 saat dilimiyle kesin birinci gibi görünür.",
                    "tts": "Haritaya baktığında dünyanın en geniş ülkesi Rusya tam on bir saat dilimiyle kesin birinci gibi görünür.",
                },
                {
                    "tag": "DİĞER DEVLER",
                    "headline": "ABD VE ÇİN",
                    "body": "Amerika Birleşik Devletleri topraklarıyla 11 saat dilimine ulaşırken, devasa Çin ise siyasi tercihle tüm ülkede tek bir saat dilimi kullanır.",
                    "tts": "Amerika on bir saat dilimine ulaşırken, devasa Çin tüm ülkede yalnızca tek bir saat dilimi kullanır.",
                },
                {
                    "tag": "SÜRPRİZ LİDER",
                    "headline": "TAM 12 SAAT DİLİMİ!",
                    "body": "Ama haritada küçücük duran bir ülke tam 12 farklı saat dilimiyle hem Rusya'yı hem ABD'yi geçip dünya birincisi oluyor.",
                    "tts": "Ama haritada küçücük duran bir ülke tam on iki saat dilimiyle hem Rusya'yı hem Amerika'yı geçip dünya birincisi oluyor.",
                },
            ],
            "options": [
                "A) Birleşik Krallık",
                "B) Fransa",
                "C) Kanada",
            ],
            "correct_opt": "B",
            "question": "Sence tam 12 saat dilimiyle dünya birincisi olan ülke hangisi?",
            "tts_question": "Sence tam on iki saat dilimiyle dünya birincisi olan ülke hangisi? A, Birleşik Krallık. B, Fransa. C, Kanada. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Tam 12 saat dilimiyle Rusya'yı bile geçen ülke hangisi?",
            "tts_recap": "Dün sormuştuk. Tam on iki saat dilimiyle Rusya'yı bile geçen o sürpriz ülke hangisi?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) FRANSA (12 SAAT DİLİMİ)!",
            "tts_reveal": "Doğru cevap B şıkkı, Fransa! Haritada küçük görünse de denizaşırı toprakları tüm okyanuslara yayılmış durumda.",
            "beats": [
                {
                    "tag": "GİZLİ COĞRAFYA",
                    "headline": "HER OKYANUSTA TOPRAĞI VAR",
                    "body": "Karayipler'deki Guadeloupe, Güney Amerika'daki Fransız Guyanası, Hint Okyanusu'ndaki Reunion ve Pasifik'teki Tahiti resmi olarak Fransa toprağıdır.",
                    "tts": "Karayipler'den Hint Okyanusu'na ve Pasifik'teki Tahiti'ye kadar pek çok ada resmi olarak Fransa toprağı sayılır.",
                },
                {
                    "tag": "EN İLGİNÇ KOMŞU",
                    "headline": "EN UZUN SINIRI BREZİLYA İLE!",
                    "body": "Bu yüzden şaşırtıcı bir gerçek daha ortaya çıkar: Fransa'nın en uzun kara sınırı Almanya veya İspanya ile değil, Güney Amerika'daki Brezilya iledir!",
                    "tts": "Üstelik bu yüzden Fransa'nın en uzun kara sınırı Almanya ya da İspanya ile değil, Güney Amerika'daki Brezilya iledir.",
                },
                {
                    "tag": "GÜNEŞ BATMAYAN TOPRAK",
                    "headline": "GÜNEŞ HİÇ BATMIYOR",
                    "body": "Paris'te gece yarısıyken Fransız Polinezyası'nda öğlen güneş tepededir; yani Fransa topraklarında yılın hiçbir saniyesinde güneş tamamen batmaz.",
                    "tts": "Paris'te gece yarısıyken Pasifik'teki adalarda öğlen güneşi parlar. Yani Fransa topraklarında yılın hiçbir saniyesinde güneş tamamen batmaz.",
                },
            ],
            "tts_outro": "Fransa'nın en uzun sınırının Brezilya olduğunu biliyor muydun? Yarın yeni gizemde görüşürüz!",
            "cta": "BREZİLYA SINIRINI BİLİYOR MUYDUN? YARIN YENİ SORU",
        },
    },

    # -------------------------------------------------------------------------
    # 19 — OPEN MYSTERY: Bal Neden 3.000 Yıl Boyunca Hiç Bozulmaz?
    # -------------------------------------------------------------------------
    {
        "id": "immortal_honey",
        "mode": "open",
        "category": "BİLİM & DOĞA",
        "title": "3.000 YILLIK BOZULMAYAN YİYECEK",
        "part1": {
            "hook": "Arkeologlar eski Mısır firavun mezarlarını açtığında 3.000 yıllık kapların içinde hala yenilebilir bir yiyecek buldu.",
            "beats": [
                {
                    "tag": "KEŞİF",
                    "headline": "3.000 YIL SONRA HALA TAZE",
                    "body": "Mezarlardaki tüm ekmekler, meyveler ve şaraplar toz olup yok olmuştu; ama mühürlü küplerdeki bal neredeyse ilk günkü gibiydi.",
                    "tts": "Mezarlardaki tüm ekmekler ve meyveler yok olmuştu. Ama mühürlü küplerdeki bal neredeyse üç bin yıl önceki ilk günkü gibiydi.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "TARİHİ GEÇMEYEN TEK GIDA",
                    "body": "Marketten aldığın bal kavanozunda son kullanma tarihi yazar ama bu sadece yasal zorunluluktur; gerçek doğal bal asla küflenmez.",
                    "tts": "Marketten aldığın balda son kullanma tarihi yazar ama bu sadece yasal zorunluluktur. Gerçek doğal bal asla küflenmez.",
                },
                {
                    "tag": "SORU",
                    "headline": "BAKTERİLER NEDEN YAŞAYAMIYOR?",
                    "body": "İçinde bu kadar şeker olmasına rağmen bakterilerin ve mantarların balın içinde tek bir gün bile üreyememesinin çok zekice bir sebebi var.",
                    "tts": "İçinde bu kadar şeker olmasına rağmen bakterilerin balın içinde üreyememesinin doğadaki çok zekice bir sebebi var.",
                },
            ],
            "question": "Peki sence arılar balı 3.000 yıl bozulmayacak hale nasıl getiriyor?",
            "tts_question": "Peki sence arılar balı tam üç bin yıl bozulmayacak hale nasıl getiriyor? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "BAL NEDEN HİÇ BOZULMAZ? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Gerçek bal 3.000 yıl geçse bile nasıl hiç bozulmuyor?",
            "tts_recap": "Dün sormuştuk. Gerçek bal üç bin yıl geçse bile nasıl hiç küflenmeden taze kalabiliyor?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "SIFIR NEM + DOĞAL ASİT + PEROKSİT!",
            "tts_reveal": "Cevap üçlü bir kimyasal kalkan! Balın suyu neredeyse yoktur, aşırı asidiktir ve arıların mide enzimi doğal antiseptik olan hidrojen peroksit üretir.",
            "beats": [
                {
                    "tag": "KALKAN 01",
                    "headline": "BAKTERİYİ KURUTUP ÖLDÜRÜR",
                    "body": "Arılar kanatlarını çırparak nektardaki suyun çoğunu buharlaştırır. Balın içine düşen herhangi bir bakteri, ozmoz yüzünden suyunu kaybedip anında kurur.",
                    "tts": "Arılar kanatlarını çırparak nektardaki suyu buharlaştırır. Balın içine düşen bir bakteri anında suyunu kaybedip kurur.",
                },
                {
                    "tag": "KALKAN 02",
                    "headline": "DOĞAL ANTİSEPTİK",
                    "body": "Arıların eklediği özel bir enzim, balın içinde az miktarda hidrojen peroksit üretir — yani eczanede yaraları temizlemek için satılan oksijenli suyun aynısını!",
                    "tts": "Arıların eklediği özel bir enzim balın içinde hidrojen peroksit üretir. Yani eczanede yara temizleyen oksijenli suyun aynısını!",
                },
                {
                    "tag": "KRİSTALLEŞME SIRRI",
                    "headline": "ŞEKERLENİNCE BOZULMAZ!",
                    "body": "Balın zamanla katılaşıp şekerlenmesi bozulduğu değil, tam tersine saf ve doğal olduğu anlamına gelir. Ilık suda bekletince anında eski haline döner.",
                    "tts": "Balın zamanla şekerlenmesi bozulduğu değil, tam tersi doğal olduğu anlamına gelir. Ilık suda bekletince anında eski haline döner.",
                },
            ],
            "tts_outro": "Balın oksijenli su ürettiğini biliyor muydun? Yarın yepyeni bir gizemde buluşalım!",
            "cta": "BU KİMYAYI BİLİYOR MUYDUN? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 20 — ABC TRIVIA MYSTERY: Köpekbalıkları Ağaçlardan Daha Eski mi?
    # -------------------------------------------------------------------------
    {
        "id": "sharks_vs_trees",
        "mode": "abc",
        "category": "ZAMAN & EVRİM",
        "title": "HANGİSİ DÜNYA'DA DAHA ESKİ?",
        "part1": {
            "hook": "Zaman algını tamamen bozacak bir doğa sorusu geliyor.",
            "beats": [
                {
                    "tag": "DÜNYA TARİHİ",
                    "headline": "400 MİLYON YIL ÖNCE",
                    "body": "İnsanoğlu Dünya'da sadece 300 bin yıldır var. Ama okyanuslar ve karalar bizden yüz milyonlarca yıl önce de doluydu.",
                    "tts": "İnsanoğlu Dünya'da sadece üç yüz bin yıldır var. Ama okyanuslar ve karalar bizden yüz milyonlarca yıl önce de doluydu.",
                },
                {
                    "tag": "ŞAŞIRTICI KARŞILAŞTIRMA",
                    "headline": "SATÜRN'ÜN HALKALARI BİLE GENÇ!",
                    "body": "Aşağıdaki 3 şeyden biri Dünya'da o kadar uzun süredir var ki, dinozorlardan bile 200 milyon yıl önce yaşıyordu.",
                    "tts": "Aşağıdaki üç şeyden biri Dünya'da o kadar uzun süredir var ki, dinozorlardan bile iki yüz milyon yıl önce vardı.",
                },
                {
                    "tag": "SEÇİMİNİ YAP",
                    "headline": "EN ESKİSİ HANGİSİ?",
                    "body": "Dikkatli düşün: Ağaçlar mı, köpekbalıkları mı, yoksa Satürn'ün halkaları mı evrende daha önce ortaya çıktı?",
                    "tts": "Dikkatli düşün. Sence ağaçlar mı, köpekbalıkları mı, yoksa Satürn'ün halkaları mı daha eski?",
                },
            ],
            "options": [
                "A) Dünya'daki ilk ağaçlar",
                "B) Okyanuslardaki köpekbalıkları",
                "C) Satürn'ün buz halkaları",
            ],
            "correct_opt": "B",
            "question": "Sence hangisi diğer ikisinden milyonlarca yıl daha eski?",
            "tts_question": "Sence hangisi diğer ikisinden milyonlarca yıl daha eski? A, ilk ağaçlar. B, köpekbalıkları. C, Satürn'ün halkaları. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Ağaçlar, köpekbalıkları ve Satürn'ün halkalarından hangisi en eski?",
            "tts_recap": "Dün sormuştuk. Ağaçlar, köpekbalıkları ve Satürn'ün halkalarından hangisi en eski?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "B) KÖPEKBALIKLARI (450 MİLYON YIL)!",
            "tts_reveal": "Doğru cevap B şıkkı! Köpekbalıkları tam dört yüz elli milyon yıldır okyanuslarda yüzüyor. Yani hem ağaçlardan hem de Satürn'ün halkalarından daha eskiler!",
            "beats": [
                {
                    "tag": "ZAMAN ÇİZELGESİ",
                    "headline": "AĞAÇLARDAN 90 MİLYON YIL ÖNCE",
                    "body": "Dünya'daki ilk gerçek ağaçlar yaklaşık 360 milyon yıl önce ortaya çıktı. O sırada köpekbalıkları okyanuslarda 90 milyon yıldır hüküm sürüyordu!",
                    "tts": "Dünya'daki ilk gerçek ağaçlar üç yüz altmış milyon yıl önce ortaya çıktı. O sırada köpekbalıkları doksan milyon yıldır okyanuslarda yüzüyordu.",
                },
                {
                    "tag": "KOZMİK ŞOK",
                    "headline": "SATÜRN'ÜN HALKALARI SADECE 100 MİLYON YAŞINDA",
                    "body": "Nasa'nın Cassini uzay aracının verilerine göre Satürn'ün halkaları sadece 100 milyon yaşında — yani köpekbalıkları varken Satürn halkasızdı!",
                    "tts": "Nasa verilerine göre Satürn'ün halkaları sadece yüz milyon yaşında. Yani köpekbalıkları varken Satürn henüz halkasızdı.",
                },
                {
                    "tag": "HAYATTA KALMA USTASI",
                    "headline": "5 BÜYÜK YOK OLUŞU ATLATTI",
                    "body": "Köpekbalıkları Dünya tarihindeki 5 büyük kitlesel yok oluşun hepsinden sağ çıkmayı başardı; dinozorları bitiren asteroit bile onları durduramadı.",
                    "tts": "Köpekbalıkları Dünya tarihindeki beş büyük kitlesel yok oluşun hepsinden sağ çıktı. Dinozorları bitiren asteroit bile onları durduramadı.",
                },
            ],
            "tts_outro": "Köpekbalıklarının ağaçlardan eski olduğunu doğru bildin mi? Yarın yeni gizem!",
            "cta": "ZAMAN ALGIN BOZULDU MU? YARIN YENİ SORU!",
        },
    },

    # -------------------------------------------------------------------------
    # 21 — OPEN MYSTERY: 1971'de Uçaktan Paraşütle Atlayıp Kaybolan Adam (Di Bi Kuper)
    # -------------------------------------------------------------------------
    {
        "id": "db_cooper",
        "mode": "open",
        "category": "ÇÖZÜLEMEYEN GİZEM",
        "title": "FBI'IN ÇÖZEMEDİĞİ TEK HAVA KORSANI",
        "part1": {
            "hook": "1971 gecesi takım elbiseli kibar bir adam yolcu uçağını kaçırdı, fidyesini aldı ve gecenin karanlığına atladı.",
            "beats": [
                {
                    "tag": "PLAN",
                    "headline": "200.000 DOLAR & 4 PARAŞÜT",
                    "body": "Den Kuper sahte adıyla uçağa binen adam, hostese bombalı bir not uzatıp 200 bin dolar nakit ve 4 adet paraşüt istedi.",
                    "tts": "Den Kuper sahte adıyla uçağa binen adam, hostese bir not uzatıp iki yüz bin dolar nakit ve dört paraşüt istedi.",
                },
                {
                    "tag": "İPUCU 01",
                    "headline": "NEDEN 4 PARAŞÜT?",
                    "body": "Yolcuları sağ salim indirip uçağı tekrar havalandırdı. Gece fırtınasında arka merdiveni açıp 3.000 metreden karanlık ormana atladı ve izini kaybettirdi.",
                    "tts": "Yolcuları indirip uçağı tekrar havalandırdı. Fırtınalı gecede arka merdiveni açıp üç bin metreden karanlık ormana atlayıp kayboldu.",
                },
                {
                    "tag": "ZEKA HAMLESİ",
                    "headline": "TEK KİŞİYDİ AMA 4 PARAŞÜT ALDI",
                    "body": "Ef Bi Ay 45 yıl boyunca bu dosyayı çözemedi. Ama polisleri en çok şaşırtan detay şuydu: Tek başınaydı ama neden özellikle 4 paraşüt istemişti?",
                    "tts": "Ef Bi Ay kırk beş yıl boyunca onu bulamadı. Ama polisleri en çok şaşırtan şey, tek başına olmasına rağmen neden özellikle dört paraşüt istediğiydi.",
                },
            ],
            "question": "Peki sence tek başına olan Di Bi Kuper neden 4 paraşüt istedi?",
            "tts_question": "Peki sence tek başına olan bu adam neden bir değil de tam dört paraşüt istedi? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "NEDEN 4 PARAŞÜT İSTEDİ? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Uçaktan tek başına atlayan Di Bi Kuper neden 4 paraşüt istedi?",
            "tts_recap": "Dün sormuştuk. Uçaktan tek başına atlayan Di Bi Kuper neden özellikle dört paraşüt istedi?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "Ef Bi Ay BOZUK PARAŞÜT VEREMESİN DİYE!",
            "tts_reveal": "Cevap inanılmaz bir zeka hamlesi! Ef Bi Ay ona bilerek bozuk veya açılmayan paraşüt vermesin diye, rehineleri de yanında atlatacakmış izlenimi yarattı!",
            "beats": [
                {
                    "tag": "PSİKOLOJİK SATRANÇ",
                    "headline": "POLİS RİSK ALAMADI",
                    "body": "Eğer tek paraşüt isteseydi Ef Bi Ay sabotajlı paraşüt verebilirdi. Dört paraşüt isteyince polisler 'mürettebatı da atlatabilir' diye düşünüp hepsini sağlam teslim etti.",
                    "tts": "Eğer tek paraşüt isteseydi polis sabotajlı paraşüt verebilirdi. Dört paraşüt isteyince mürettebatın hayatı için hepsini sağlam vermek zorunda kaldılar.",
                },
                {
                    "tag": "9 YIL SONRAKİ İPUCU",
                    "headline": "NEHİRDE BULUNAN 5.800 DOLAR",
                    "body": "1980'de 8 yaşındaki bir çocuk nehir kıyısında kazarken Kuper'ın seri numaralı fidye banknotlarından 5.800 dolar buldu; geri kalan paraya ise asla ulaşılamadı.",
                    "tts": "Seksen yılında küçük bir çocuk nehir kıyısında Kuper'ın seri numaralı paralarından beş bin sekiz yüz dolar buldu. Kalan paraya ise hiç ulaşılamadı.",
                },
                {
                    "tag": "BUGÜN",
                    "headline": "UÇAKLAR BU YÜZDEN DEĞİŞTİ",
                    "body": "Bu olaydan sonra tüm yolcu uçaklarının arka merdivenlerine havada açılmasını engelleyen 'Cooper Vane' adlı mekanik kilit takıldı!",
                    "tts": "Bu olaydan sonra tüm yolcu uçaklarının arka kapılarına havada açılmayı engelleyen Kuper kilidi zorunlu hale getirildi.",
                },
            ],
            "tts_outro": "Dört paraşüt stratejisini dün tahmin edebildin mi? Yarın yeni bir gizemde görüşürüz!",
            "cta": "BU ZEKAYI TAHMİN ETTİN Mİ? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 22 — ABC TRIVIA MYSTERY: Nasa Uzayda Yazabilen Kalem İçin Milyonlar Harcadı mı?
    # -------------------------------------------------------------------------
    {
        "id": "space_pen_myth",
        "mode": "abc",
        "category": "EFSANE VS GERÇEK",
        "title": "UZAY KALEMİ MİTİNİN GERÇEĞİ",
        "part1": {
            "hook": "Herkes 'Nasa uzay kalemine milyon dolar harcadı, Ruslar kurşun kalem kullandı' hikayesini bilir.",
            "beats": [
                {
                    "tag": "EFSANE",
                    "headline": "HER YERDE ANLATILIYOR",
                    "body": "Yıllardır sosyal medyada ve sunumlarda 'basit düşünmenin zaferi' diye anlatılan bu hikaye aslında tamamen uydurma!",
                    "tts": "Yıllardır sosyal medyada basit düşünmenin zaferi diye anlatılan bu ünlü hikaye aslında tamamen yanlış.",
                },
                {
                    "tag": "GERÇEK",
                    "headline": "İKİ TARAF DA KURŞUN KALEMLE BAŞLADI",
                    "body": "Hem Nasa hem Sovyetler ilk görevlerde kurşun kalem kullandı; ancak çok kısa sürede kurşun kalemin uzay aracında korkunç bir tehlike yarattığı anlaşıldı.",
                    "tts": "Hem Nasa hem Sovyetler ilk uçuşlarda kurşun kalem kullandı. Ama kısa sürede kurşun kalemin uzayda büyük bir tehlike yarattığı görüldü.",
                },
                {
                    "tag": "SORU",
                    "headline": "KURŞUN KALEM NEDEN YASAKLANDI?",
                    "body": "Sıfır yerçekimli bir uzay kapsülünde basit bir kurşun kalem neden ölümcül bir güvenlik riski oluşturur?",
                    "tts": "Peki sıfır yerçekimli bir uzay kapsülünde basit bir kurşun kalem neden ciddi bir güvenlik riski oluşturur?",
                },
            ],
            "options": [
                "A) Ucu kırılıp havada süzülerek kısa devre ve yangın çıkarır",
                "B) Uzaydaki radyasyon kurşun kalem yazısını anında siler",
                "C) Basınç farkı yüzünden tahta gövde kapsülde patlar",
            ],
            "correct_opt": "A",
            "question": "Sence uzayda kurşun kalem kullanmak neden tehlikelidir?",
            "tts_question": "Sence uzayda kurşun kalem neden tehlikelidir? A, kırılan uçlar kısa devre ve yangın çıkarır. B, radyasyon yazıyı siler. C, tahta gövde patlar. Videoyu durdur, cevabını yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Uzay kapsülünde kurşun kalem kullanmak neden yasaklandı?",
            "tts_recap": "Dün sormuştuk. Uzay kapsülünde basit bir kurşun kalem kullanmak neden büyük bir tehlike yaratır?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "A) KISA DEVRE & YANGIN RİSKİ!",
            "tts_reveal": "Doğru cevap A şıkkı! Kurşun kalemin ucu elektriği ileten grafittir. Kırılan minik parçalar havada süzülüp elektronik panellere girer ve saf oksijenli kabinde yangın çıkarabilir!",
            "beats": [
                {
                    "tag": "GÖRÜNMEZ TEHLİKE",
                    "headline": "ASTRONOTUN GÖZÜNE KAÇIYOR",
                    "body": "Ayrıca kırılan grafit tozları ve ahşap kıymıkları yerçekimi olmadığı için yere düşmez; havada asılı kalıp astronotların gözüne ve ciğerlerine kaçar.",
                    "tts": "Ayrıca kırılan grafit tozları yere düşmeyip havada asılı kalır, ve astronotların gözüne veya ciğerlerine kaçabilir.",
                },
                {
                    "tag": "MİLYON DOLAR YALANI",
                    "headline": "NASA 1 DOLAR BİLE HARCAMADI",
                    "body": "Basınçlı uzay kalemini Nasa değil, Pol Fişır adlı özel bir mucit kendi parasıyla geliştirdi ve NASA'ya tanesini sadece 2.95 dolara sattı!",
                    "tts": "Basınçlı uzay kalemini Nasa değil, Pol Fişır adlı özel bir mucit kendi parasıyla geliştirdi ve NASA'ya tanesini sadece üç dolara sattı.",
                },
                {
                    "tag": "EN KOMİK SON",
                    "headline": "RUSLAR DA AYNISINI SATIN ALDI!",
                    "body": "Hatta Sovyetler Birliği de 1969'da kurşun kalemden vazgeçip aynı Amerikalı mucitten 100 adet Fisher uzay kalemi satın aldı!",
                    "tts": "Hatta Sovyetler Birliği de altmış dokuzda kurşun kalemden vazgeçip aynı Amerikalı mucitten yüz adet uzay kalemi satın aldı.",
                },
            ],
            "tts_outro": "Bu ünlü efsanenin gerçeğini öğrenmek hoşuna gitti mi? Yarın yeni bir gizem geliyor!",
            "cta": "EFSANEYİ ÇÜRÜTTÜK! YARIN YENİ GİZEM",
        },
    },

    # -------------------------------------------------------------------------
    # 23 — OPEN MYSTERY: Satrançta İlk 4 Hamleden Sonraki Olasılık Sayısı
    # -------------------------------------------------------------------------
    {
        "id": "chess_vs_atoms",
        "mode": "open",
        "category": "MATEMATİK & ZEKÂ",
        "title": "EVRENDEKİ ATOMLARDAN BÜYÜK OYUN",
        "part1": {
            "hook": "Önündeki küçük 64 karelik satranç tahtasında, evrenin kendisinden daha büyük bir sayı saklı.",
            "beats": [
                {
                    "tag": "BAŞLANGIÇ",
                    "headline": "SADECE İLK 2 HAMLE",
                    "body": "Beyaz ilk hamlesini 20 farklı şekilde yapabilir. Siyah da karşılık verince henüz ilk turda 400 farklı tahta oluşur.",
                    "tts": "Beyaz ilk hamlesini yirmi farklı şekilde yapabilir. Siyah da karşılık verince henüz ilk turda dört yüz farklı tahta oluşur.",
                },
                {
                    "tag": "PATLAMA",
                    "headline": "4 HAMLEDE 318 MİLYAR!",
                    "body": "İki taraf sadece üçer hamle oynadığında olasılık sayısı 121 milyona, dörder hamlede ise tam 318 milyara fırlar.",
                    "tts": "İki taraf sadece dörder hamle oynadığında mümkün olan farklı oyun sayısı tam üç yüz on sekiz milyara fırlar.",
                },
                {
                    "tag": "BÜYÜK KARŞILAŞTIRMA",
                    "headline": "GÖZLEMLENEBİLİR EVREN",
                    "body": "Gözlemlenebilir evrendeki tüm yıldızlar, galaksiler ve gezegenlerdeki toplam atom sayısı yaklaşık 10 üzeri 80'dir.",
                    "tts": "Gözlemlenebilir evrendeki tüm yıldızlar ve galaksilerdeki toplam atom sayısı yaklaşık on üzeri seksen kadardır.",
                },
            ],
            "question": "Peki sence oynanabilecek toplam satranç oyunu sayısı evrendeki atomlardan fazla mıdır?",
            "tts_question": "Peki sence oynanabilecek toplam farklı satranç oyunu sayısı, tüm evrendeki atomlardan daha mı fazladır? Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "ATOMLAR MI, SATRANÇ MI BÜYÜK? YORUMA YAZ — CEVAP YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: Toplam satranç oyunu sayısı mı büyük, evrendeki atom sayısı mı?",
            "tts_recap": "Dün sormuştuk. Oynanabilecek toplam satranç oyunu sayısı mı daha büyük, yoksa evrendeki tüm atomların sayısı mı?",
            "reveal_tag": "GERÇEK CEVAP",
            "reveal_title": "SATRANÇ TAM 10^40 KAT DAHA BÜYÜK!",
            "tts_reveal": "Cevap zihin yakıcı! Oynanabilecek satranç oyunu sayısı yaklaşık on üzeri yüz yirmi. Yani evrendeki toplam atom sayısından katrilyonlarca kat daha fazla!",
            "beats": [
                {
                    "tag": "SHANNON SAYISI",
                    "headline": "10 ÜZERİ 120!",
                    "body": "Bilgi teorisinin babası Klod Şenın, sadece ortalama 40 hamlelik mantıklı satranç oyunlarının sayısını 10 üzeri 120 olarak hesapladı.",
                    "tts": "Bilgi teorisinin babası Klod Şenın, mantıklı satranç oyunlarının sayısını on üzeri yüz yirmi olarak hesapladı.",
                },
                {
                    "tag": "BENZERSİZ OYUN",
                    "headline": "HER MAÇ İNSANLIKTA İLK KEZ!",
                    "body": "Bu yüzden bugün arkadaşına karşı oynadığın rastgele bir satranç oyununun 15. hamlesinden sonrası, büyük ihtimalle insanlık tarihinde ilk kez oynanıyordur!",
                    "tts": "Bu yüzden bugün oynadığın bir satranç maçının on beşinci hamlesinden sonrası, büyük ihtimalle insanlık tarihinde ilk kez oynanıyordur.",
                },
                {
                    "tag": "YAPAY ZEKA BİLE ÇÖZEMEDİ",
                    "headline": "KABA KUVVET İMKANSIZ",
                    "body": "Dünyadaki tüm süper bilgisayarlar evrenin başından beri çalışsa bile satrancın tüm olasılıklarını tek tek hesaplayamaz; bu yüzden yapay zeka sezgiyle oynar.",
                    "tts": "Dünyadaki tüm süper bilgisayarlar evrenin başından beri çalışsa bile tüm ihtimalleri bitiremez. Bu yüzden yapay zeka sezgiyle oynar.",
                },
            ],
            "tts_outro": "Satrancın evrendeki atomları katladığını tahmin edebildin mi? Yarın yeni gizem!",
            "cta": "AKLIN YANDI MI? YARIN YENİ GİZEM!",
        },
    },

    # -------------------------------------------------------------------------
    # 24 — ABC TRIVIA MYSTERY: Vücudumuzdaki En Güçlü Kas Hangisi?
    # -------------------------------------------------------------------------
    {
        "id": "strongest_muscle",
        "mode": "abc",
        "category": "İNSAN VÜCUDU",
        "title": "VÜCUDUN EN GÜÇLÜ KASI HANGİSİ?",
        "part1": {
            "hook": "İnsan vücudundaki ağırlığına oranla en büyük basıncı üreten kas, çoğunun sandığı kas değil.",
            "beats": [
                {
                    "tag": "YANILGI",
                    "headline": "DİL Mİ, BACAK MI?",
                    "body": "Yıllardır okulda ve internette 'vücudun en güçlü kası dildir' denir ama dil aslında tek bir kas bile değil, 8 küçük kasın grubudur.",
                    "tts": "Yıllardır vücudun en güçlü kası dildir denir. Ama dil aslında tek bir kas bile değil, sekiz küçük kasın birleşimidir.",
                },
                {
                    "tag": "REKOR GÜÇ",
                    "headline": "90 KİLOGRAM BASINÇ!",
                    "body": "İnsan vücudunda küçücük boyutuna rağmen azı dişleri üzerinde neredeyse 90 kilogramlık korkunç bir sıkıştırma gücü üretebilen tek bir kas var.",
                    "tts": "İnsan vücudunda küçücük boyutuna rağmen neredeyse doksan kilogramlık dev bir sıkıştırma gücü üretebilen özel bir kas var.",
                },
                {
                    "tag": "SEÇİMİNİ YAP",
                    "headline": "EN GÜÇLÜ HANGİSİ?",
                    "body": "Peki uyguladığı kuvvet bakımından vücudun en güçlü kası aşağıdakilerden hangisidir?",
                    "tts": "Peki uyguladığı kuvvet bakımından insan vücudunun en güçlü kası hangisidir?",
                },
            ],
            "options": [
                "A) Çene kası (Masseter)",
                "B) Kalp kası",
                "C) Baldır kası",
            ],
            "correct_opt": "A",
            "question": "Sence ağırlığına göre en yüksek kuvveti üreten kas hangisi?",
            "tts_question": "Sence ağırlığına göre en yüksek basıncı üreten kas hangisi? A, çene kası. B, kalp kası. C, baldır kası. Videoyu durdur, tahminini yorumlara yaz!",
            "cta": "A, B Mİ C Mİ? YORUMA YAZ — CEVABI YARIN!",
        },
        "part2": {
            "recap": "Dün sormuştuk: İnsan vücudunda ağırlığına oranla en büyük basıncı hangi kas üretir?",
            "tts_recap": "Dün sormuştuk. İnsan vücudunda ağırlığına oranla en büyük kuvveti hangi kas üretir?",
            "reveal_tag": "DOĞRU ŞIK",
            "reveal_title": "A) ÇENE KASI (MASSETER)!",
            "tts_reveal": "Doğru cevap A şıkkı! Yanaklarımızın yanındaki çene kası yani masseter, ağırlığına oranla vücudumuzun en güçlü kasıdır.",
            "beats": [
                {
                    "tag": "KORKUNÇ GÜÇ",
                    "headline": "DİŞİNİ KIRABİLİR!",
                    "body": "Çene kasın o kadar güçlüdür ki, beynin koruma refleksi koymasa kendi dişlerini bile kırabilecek kadar basınç üretebilir.",
                    "tts": "Çene kasın o kadar güçlüdür ki, beynin koruma refleksi olmasa kendi dişlerini kırabilecek kadar kuvvet üretebilir.",
                },
                {
                    "tag": "DİĞER ŞAMPİYONLAR",
                    "headline": "EN ÇALIŞKANI KALP!",
                    "body": "Ama 'en yorulmayan kas' dersen lider kesinlikle kalptir: Ömür boyu hiç durmadan 2.5 milyardan fazla kez atıp dev bir havuzu dolduracak kadar kan pompalar.",
                    "tts": "Ama en yorulmayan kas dersen şampiyon kesinlikle kalptir. Ömür boyu hiç durmadan iki buçuk milyardan fazla kez atar.",
                },
                {
                    "tag": "EN BÜYÜK KAS",
                    "headline": "KALÇA KASI",
                    "body": "Hacim olarak en büyük kas ise bizi dik tutan ve merdiven çıkaran kalça kasıdır. Yani vücudunda her kategorinin ayrı bir şampiyonu var!",
                    "tts": "Hacim olarak en büyük kas ise bizi dik tutan kalça kasıdır. Yani vücudunda her kategorinin ayrı bir şampiyonu var.",
                },
            ],
            "tts_outro": "Çene kasını doğru tahmin edebildin mi? Yarın yepyeni bir gizem seni bekliyor!",
            "cta": "DOĞRU BİLENLER YORUMA! YARIN YENİ GİZEM",
        },
    },
]

try:
    from mystery_bank_extra import EXTRA_MYSTERY_STORIES
    MYSTERY_BANK.extend(EXTRA_MYSTERY_STORIES)
except Exception:
    pass

