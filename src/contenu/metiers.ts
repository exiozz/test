import type { Metier } from "./types";

/**
 * Les sept métiers, avec les textes de l'ancien site repris mot pour mot
 * (relevé du 17/09/2026). Les fautes d'origine sont conservées : le client
 * doit valider chaque correction. Seules les `description` (méta) ont été
 * rédigées pour la refonte.
 */
export const metiers: Metier[] = [
  {
    slug: "enseignes",
    ordre: 1,
    nom: "Enseignes",
    titre: "Enseignes",
    accroche: "Nous vous accompagnons de la conception à la pose de vos supports publicitaires.",
    description:
      "Enseignes personnalisées, lumineuses ou non, en plexiglas, PVC, aluminium, bois ou en relief. Conception, fabrication et pose à Servon-sur-Vilaine, près de Rennes.",
    introduction: [
      "Chez Access Pub Com, nous créons des enseignes personnalisées, qu’elles soient lumineuses ou non, en plexi, PVC, aluminium, bois ou en relief.",
      "Nous vous accompagnons à chaque étape, de la conception à l’installation, pour assurer un impact visuel remarquable. Faites confiance à notre expertise pour des solutions qui mettent en valeur votre image.",
    ],
    blocs: [],
    entrees: {
      titre: "Les différentes enseignes",
      chapo:
        "Une enseigne bien conçue et bien positionnée capte l’attention et attire les clients. Découvrez nos options adaptées à tous les besoins :",
      liste: [
        { titre: "Enseignes en Plexiglas", texte: "Élégantes, transparentes et modernes, pour un effet contemporain." },
        { titre: "Enseignes Lumineuses", texte: "LED ou néons, pour une visibilité 24/7." },
        { titre: "Enseignes en PVC", texte: "Légères, durables et personnalisables." },
        { titre: "Enseignes en Aluminium", texte: "Robustes et modernes, pour un design épuré." },
        { titre: "Enseignes en Bois", texte: "Authentiques et naturelles, idéales pour un look chaleureux." },
      ],
      conclusion: "Choisissez l’enseigne qui mettra en valeur votre entreprise et attirera les regards !",
    },
    complement: {
      titre: "Plus d’informations sur nos enseignes et services",
      introduction: [
        "Chez Access Pub Com, nous proposons une large gamme d’enseignes pour répondre aux besoins de chaque commerçant. Que vous cherchiez une enseigne lumineuse, en relief, en bois ou en plexiglasse, nous avons la solution idéale pour votre boutique.",
      ],
      titreTypes: "Types d’Enseignes",
      types: [
        {
          titre: "Enseignes Lumineuses : Visibilité 24/7",
          paragraphes: [
            "Les enseignes lumineuses sont incontournables pour maximiser la visibilité de votre entreprise, de jour comme de nuit. Que vous optiez pour des enseignes à LED ou des enseignes néon, ces modèles offrent une lumière brillante et claire qui attire l’attention des passants, même dans les environnements sombres ou la nuit. Les enseignes lumineuses sont idéales pour les commerces situés dans des zones très fréquentées ou pour ceux qui veulent se démarquer visuellement dans des quartiers animés.",
            "Les enseignes LED sont également économiques et durables, offrant une consommation énergétique réduite tout en garantissant une longue durée de vie. Si vous recherchez une enseigne qui combine visibilité et efficacité énergétique, les solutions lumineuses sont un excellent choix.",
          ],
        },
        {
          titre: "Enseignes en PVC : Légères, Durables et Personnalisables",
          paragraphes: [
            "Les enseignes en PVC sont parmi les plus courantes et les plus polyvalentes. Légères, économiques et résistantes aux intempéries, elles sont idéales pour des enseignes extérieures ou intérieures. Le PVC permet une personnalisation facile en termes de couleurs et de designs, tout en offrant une grande résistance aux conditions climatiques difficiles.",
            "En plus de sa durabilité, le PVC est un matériau qui offre une finishes lisses et une impression de haute qualité, ce qui le rend parfait pour des logos ou des messages publicitaires clairs et visibles. Si vous cherchez une enseigne fonctionnelle et abordable, le PVC est une option à considérer sérieusement.",
          ],
        },
        {
          titre: "Enseignes en Aluminium : Élégance et Modernité",
          paragraphes: [
            "Si vous souhaitez une enseigne à la fois élégante et moderne, les enseignes en aluminium sont un choix de qualité. L’aluminium est un matériau robuste et résistant aux conditions climatiques extrêmes, ce qui en fait une solution idéale pour les enseignes extérieures soumises aux intempéries. Il offre également un aspect très contemporain, avec une finition lisse et brillante qui attire le regard.",
            "L’aluminium est souvent utilisé pour des enseignes d’entreprise haut de gamme ou des commerces souhaitant véhiculer une image de professionnalisme et de sophistication. Il peut être gravé ou découpé pour créer des designs modernes et élégants.",
          ],
        },
        {
          titre: "Enseignes en Bois : Authentiques et Naturelles",
          paragraphes: [
            "Les enseignes en bois apportent une touche naturelle et authentique qui peut être très attrayante pour certains types d’entreprises, telles que les magasins bio, les restaurants ou les boutiques artisanales. Le bois est un matériau chaleureux qui reflète une image d’authenticité et de tradition.",
            "Disponible dans divers types de finitions, le bois peut être gravé, peint ou laissé dans son état brut pour donner un style vintage ou rustique. De plus, le bois est un excellent choix pour les entreprises qui souhaitent communiquer leur engagement en matière de développement durable, en utilisant des matériaux éco-responsables.",
          ],
        },
        {
          titre: "Enseignes en Plexiglas : Design Contemporain et Esthétique",
          paragraphes: [
            "Le plexiglas est un matériau moderne, élégant et transparent, qui offre une excellente alternative aux matériaux traditionnels. Les enseignes en plexiglas sont très populaires pour des designs épurés et sophistiqués. Leur transparence permet de créer des effets visuels intéressants, tout en conservant une légèreté et une résistance aux impacts et aux conditions extérieures.",
            "En outre, le plexiglas peut être gravé, imprimé ou découpé pour créer des designs uniques. Que ce soit pour des enseignes intérieures ou extérieures, le plexiglas est une solution parfaite pour un design contemporain et moderne, tout en étant facile à entretenir.",
          ],
        },
      ],
      titreAvantages: "Avantages de Nos Enseignes",
      avantages: [
        { titre: "Visibilité Maximale", texte: "Augmentez la notoriété de votre marque avec des enseignes attrayantes qui captent l’attention des passants." },
        { titre: "Personnalisation", texte: "Chaque enseigne peut être conçue sur mesure pour refléter l’identité de votre marque, vous permettant de vous démarquer de la concurrence." },
        { titre: "Matériaux de Qualité", texte: "Nous utilisons des matériaux robustes et esthétiques, garantissant une durabilité et un impact visuel optimal." },
        { titre: "Solutions Clés en Main", texte: "Nous vous accompagnons tout au long du processus, de la conception à l’installation, pour assurer un résultat conforme à vos attentes." },
      ],
      conclusion:
        "Investir dans une enseigne de qualité est essentiel pour toute boutique souhaitant se démarquer. Avec notre gamme variée d’enseignes lumineuses, en relief, en bois et en plexiglasse, Access Pub Com vous offre la solution parfaite pour attirer et fidéliser vos clients. Contactez-nous dès aujourd’hui pour discuter de votre projet et bénéficier d’une enseigne qui reflète l’esprit de votre commerce.",
    },
    lienExterne: null,
  },
  {
    slug: "signaletique",
    ordre: 2,
    nom: "Signalétique",
    titre: "La signalétique",
    accroche: "Orientez, informer, guider vos visiteurs grâce à la signalétique.",
    description:
      "Marquages au sol, vitrophanie et panneaux directionnels pour commerces et entreprises du bassin rennais. Conception et installation par Access Pub Com.",
    introduction: [
      "Chez Access Pub Com, nous offrons une large gamme de solutions de signalétique, qu’il s’agisse de marquages au sol, de vitrophanie ou de panneaux directionnels.",
      "Nous vous accompagnons à chaque étape, de la conception à l’installation, pour garantir une orientation claire et un impact visuel efficace. Faites confiance à notre expertise pour des solutions qui améliorent l’accueil de vos visiteurs et renforcent votre image.",
    ],
    blocs: [
      {
        titre: "Sur toutes les surfaces",
        media: "image00044-1-3953460259-e1733847190896",
        paragraphes: [
          "La signalétique est polyvalente et peut être installée sur toutes les surfaces. Quelle que soit la surface, chaque espace devient un outil d’information et d’orientation. Elles s’adaptent pour enrichir l’expérience des visiteurs et renforcer l’identité de votre marque.",
        ],
      },
    ],
    entrees: null,
    complement: {
      titre: "Plus d’informations sur notre signalétique et services",
      introduction: [
        "Chez Access Pub Com, opérant sur tous le bassin rennais, nous proposons une large gamme de solutions de signalétique pour les commerçants et les entreprises. Que vous ayez besoin de marquages au sol, de vitrophanie ou de panneaux directionnels, nous avons la solution idéale pour optimiser l’orientation et l’information de vos visiteurs.",
      ],
      titreTypes: "Types de Signalétique",
      types: [
        {
          titre: "Marquages au Sol",
          paragraphes: [
            "Nos marquages au sol sont conçus pour guider vos clients de manière durable et résistante. Ils apportent une clarté visuelle qui améliore la circulation et met en avant vos offres spéciales, tout en étant parfaits pour les environnements intérieurs et extérieurs.",
          ],
        },
        {
          titre: "Vitrophanie",
          paragraphes: [
            "Les éléments de vitrophanie que nous proposons ajoutent une touche esthétique à vos fenêtres tout en fournissant des informations essentielles sur vos services. Ils renforcent la confidentialité tout en laissant passer la lumière, créant ainsi une atmosphère agréable pour vos visiteurs.",
          ],
        },
        {
          titre: "Panneaux Directionnels",
          paragraphes: [
            "Nos panneaux directionnels facilitent l’orientation dans votre espace commercial. Clairs et attractifs, ils aident les visiteurs à naviguer aisément, améliorant leur expérience globale et augmentant la satisfaction client.",
          ],
        },
      ],
      titreAvantages: "Avantages de Nos Solutions de Signalétique",
      avantages: [
        { titre: "Visibilité Optimale", texte: "Augmentez la notoriété de votre marque grâce à une signalétique attrayante qui capte l’attention des passants." },
        { titre: "Adaptabilité", texte: "Chaque solution est conçue sur mesure pour refléter l’identité unique de votre commerce et dans ses environs, vous permettant de vous démarquer de la concurrence." },
        { titre: "Durabilité", texte: "Nos produits sont fabriqués avec des matériaux robustes, garantissant une longévité même en cas d’utilisation quotidienne et d’exposition aux intempéries." },
        { titre: "Installation Rapide", texte: "Nous assurons une installation rapide, sans nécessiter la fermeture de votre commerce, afin de minimiser les perturbations et de maintenir vos activités." },
      ],
      conclusion:
        "Investir dans une signalétique de qualité est essentiel pour toute entreprise souhaitant améliorer l’accueil de ses clients. Avec notre gamme variée de solutions, Access Pub Com vous offre la possibilité de transformer votre espace en un lieu accueillant et informatif. Contactez-nous dès aujourd’hui pour discuter de vos projets et découvrir comment notre signalétique peut enrichir l’expérience de vos visiteurs.",
    },
    lienExterne: null,
  },
  {
    slug: "covering-marquage-publicitaire",
    ordre: 3,
    nom: "Covering & Marquage publicitaire",
    titre: "Covering & Marquage publicitaire",
    accroche: "Véhiculer l’image de votre entreprise à chacun de vos déplacements.",
    description:
      "Covering complet, semi-covering et marquage publicitaire de véhicules et de surfaces, à Rennes et dans le bassin rennais. Conception et pose par Access Pub Com.",
    introduction: [
      "Chez Access Pub Com, nous proposons des solutions de covering, de semi-covering et de marquage publicitaire adaptées à vos besoins. Que ce soit pour revêtir complètement un véhicule, personnaliser partiellement un espace ou créer des supports graphiques percutants, nous vous accompagnons à chaque étape, de la conception à l’installation.",
      "Faites confiance à notre expertise pour des solutions qui maximisent votre visibilité et mettent en valeur votre image.",
    ],
    blocs: [
      {
        titre: "Marquage publicitaire",
        paragraphes: [
          "Le marquage publicitaire englobe les solutions graphiques comme les stickers et affichages utilisés pour promouvoir une marque. Ces supports attirent l’attention et véhiculent des messages clairs, renforçant ainsi la visibilité et l’identité de l’entreprise.",
        ],
      },
      {
        titre: "Semi covering",
        paragraphes: [
          "Le semi-covering est une personnalisation partielle d’un véhicule ou d’une surface avec un film adhésif. Il met en avant des éléments spécifiques, comme des logos, tout en conservant une partie de l’apparence d’origine.",
        ],
      },
      {
        titre: "Covering complet",
        paragraphes: [
          "Le covering est une technique qui consiste à recouvrir entièrement un véhicule ou une surface avec un film adhésif personnalisé. Cela permet de créer un impact visuel fort tout en protégeant la surface d’origine, idéal pour promouvoir une marque de manière efficace.",
        ],
      },
    ],
    entrees: null,
    complement: {
      titre: "Plus d’information sur nos services de covering & marquage publicitaire",
      introduction: [
        "Chez Access Pub Com, nous proposons une large gamme de solutions de communication visuelle adaptées à vos besoins, que vous soyez commerçant à Rennes ou dans ses alentours. Que vous recherchiez du covering, du semi-covering ou du marquage publicitaire, nous avons la solution idéale pour renforcer la visibilité de votre entreprise.",
      ],
      titreTypes: "Types de Solutions",
      types: [
        {
          titre: "Covering complet",
          paragraphes: [
            "Le covering permet de recouvrir entièrement un véhicule ou une surface avec un film adhésif personnalisé, transformant ainsi n’importe quel support en un outil de communication percutant. C’est une excellente manière d’attirer l’attention sur la route.",
          ],
        },
        {
          titre: "Semi-Covering",
          paragraphes: [
            "Le semi-covering offre une personnalisation partielle, mettant en avant des éléments clés comme des logos ou des messages tout en conservant une partie de l’apparence d’origine. Cette méthode est parfaite pour ceux qui souhaitent marquer leur présence sans recouvrir totalement leur support.",
          ],
        },
        {
          titre: "Marquage Publicitaire",
          paragraphes: [
            "Le marquage publicitaire comprend des solutions graphiques telles que des stickers. Ces supports sont conçus pour captiver l’attention et transmettre des messages clairs, renforçant ainsi votre identité de marque.",
          ],
        },
      ],
      titreAvantages: "Avantages de Nos Solutions",
      avantages: [
        { titre: "Visibilité Maximale", texte: "Augmentez la notoriété de votre marque avec des solutions attractives qui captent l’attention." },
        { titre: "Personnalisation", texte: "Chaque projet est conçu sur mesure pour refléter l’identité unique de votre entreprise, vous démarquant ainsi de la concurrence." },
        { titre: "Matériaux de Qualité", texte: "Nous utilisons des matériaux robustes et esthétiques, garantissant durabilité et impact visuel optimal." },
        { titre: "Accompagnement Complet", texte: "Nous vous accompagnons de la conception à l’installation pour assurer un résultat conforme à vos attentes." },
      ],
      conclusion:
        "Investir dans le covering, le semi-covering ou le marquage publicitaire est essentiel pour toute entreprise souhaitant se démarquer. Avec notre expertise, Access Pub Com vous offre des solutions efficaces pour attirer et fidéliser vos clients. Contactez-nous dès aujourd’hui pour discuter de votre projet et donner une nouvelle dimension à votre visibilité dans le bassin rennais et ses environs.",
    },
    lienExterne: null,
  },
  {
    slug: "textiles",
    ordre: 4,
    nom: "Textiles",
    titre: "Les textiles",
    accroche: "Des vêtements personnalisés aux couleurs de votre structure.",
    description:
      "Flocage, sérigraphie, broderie, transfert et sublimation sur t-shirts, polos, sweats et vestes. Vêtements professionnels et articles promotionnels personnalisés près de Rennes.",
    introduction: [
      "Chez Access Pub Com, nous proposons une gamme complète de solutions textiles personnalisées pour répondre à tous vos besoins. Que ce soit pour des vêtements professionnels, des articles promotionnels ou des accessoires, nous offrons des techniques variées pour embellir vos textiles.",
      "Nous vous accompagnons à chaque étape, de la conception à la réalisation, pour garantir un résultat de haute qualité qui reflète l’identité de votre marque. Faites confiance à notre expertise pour des solutions textiles qui renforcent votre image et attirent l’attention.",
    ],
    blocs: [
      {
        titre: "Sur n’importe quels vêtements",
        media: "img_3099",
        paragraphes: [
          "Il est possible de travailler sur n’importe quel type de vêtement. Que ce soit des t-shirts, des polos, des sweats ou des vestes, nos solutions de personnalisation s’adaptent à tous les supports. Cette flexibilité permet de créer des designs uniques qui reflètent l’identité de votre marque, quel que soit le textile choisi.",
        ],
      },
      {
        titre: "Des techniques de qualités",
        media: "img_6099",
        paragraphes: [
          "Des techniques de haute qualité sont utilisées pour garantir des résultats impeccables. Que ce soit pour le flocage, la sérigraphie ou la broderie, chaque méthode assure des impressions nettes et durables, reflétant fidèlement l’identité de votre marque.",
        ],
      },
      {
        titre: "Durable et esthétique",
        media: "img_7270",
        paragraphes: [
          "Les impressions réalisées sont à la fois durables et esthétiques. Les techniques employées garantissent des designs attrayants qui résistent à l’usure, assurant ainsi une longévité optimale. Chaque produit est conçu pour maintenir son apparence et sa qualité, reflétant ainsi l’identité de votre marque de manière élégante.",
        ],
      },
    ],
    entrees: {
      titre: "Types de Solutions Textiles",
      liste: [
        { titre: "Flocage", texte: "Une méthode qui ajoute une texture veloutée et attrayante aux designs, idéale pour des vêtements uniques." },
        { titre: "Sérigraphie", texte: "Cette technique permet des impressions nettes et colorées, parfaites pour des séries de vêtements." },
        { titre: "Broderie", texte: "Pour une finition élégante et professionnelle, la broderie offre une durabilité inégalée et une esthétique raffinée." },
        { titre: "Transfert et Sublimation", texte: "Ces méthodes permettent d’appliquer des designs complexes et colorés, adaptés à divers textiles." },
      ],
    },
    complement: {
      titre: "Plus d’informations sur nos textiles et services",
      introduction: [
        "Chez Access Pub Com, nous proposons une large gamme de solutions textiles pour répondre à tous vos besoins, que ce soit pour des vêtements professionnels, des articles promotionnels ou des accessoires. Nos techniques de personnalisation incluent le flocage, la sérigraphie, la broderie et bien d’autres, garantissant des impressions à la fois durables et esthétiques.",
      ],
      titreTypes: null,
      types: [],
      titreAvantages: "Avantages de Nos Solutions",
      avantages: [
        { titre: "Qualité Supérieure", texte: "Chaque méthode utilisée garantit des impressions durables et visuellement attrayantes, quel que soit le vêtement." },
        { titre: "Personnalisation Totale", texte: "Les solutions sont conçues sur mesure pour refléter l’identité unique de votre marque." },
        { titre: "Accompagnement Complet", texte: "Nous vous guidons tout au long du processus, de la conception à la réalisation." },
      ],
      conclusion:
        "Investir dans des solutions textiles de qualité est essentiel pour toute entreprise souhaitant se démarquer. Avec Access Pub Com, vous bénéficiez d’une expertise reconnue dans le bassin rennais et ses alentours, assurant que vos textiles reflètent parfaitement l’esprit de votre marque. Contactez-nous dès aujourd’hui pour discuter de votre projet et donner vie à vos idées !",
    },
    lienExterne: null,
  },
  {
    slug: "imprimerie-objets-publicitaires",
    ordre: 5,
    nom: "Petite imprimerie & Objets publicitaires",
    titre: "Imprimerie & objets pub",
    accroche: null,
    description:
      "Cartes de visite, dépliants, brochures, agendas et objets publicitaires personnalisés — mugs, gourdes, crayons, parapluies. Petite imprimerie à Servon-sur-Vilaine.",
    introduction: [],
    blocs: [
      {
        titre: "Petite imprimerie",
        media: "img_4139",
        paragraphes: [
          "Découvrez notre imprimerie, spécialisée dans la création de supports variés : cartes de visite, dépliants, brochures, agendas et bien plus. Nous vous offrons des solutions personnalisées pour tous vos besoins. Faites briller votre image avec des impressions de qualité !",
        ],
      },
      {
        titre: "Objets publicitaires",
        media: "image00054",
        paragraphes: [
          "Découvrez notre gamme d’objets publicitaires personnalisables ! Nous proposons des mugs, gourdes, masques, crayons, parapluies et bien d’autres articles, parfaits pour promouvoir votre marque ou événement. Offrez des cadeaux originaux et pratiques qui marqueront les esprits !",
        ],
      },
    ],
    entrees: null,
    complement: null,
    lienExterne: {
      libelle: "Découvrez notre nouvelle gamme",
      url: "https://catalog.hideagifts.com/main/kHWjJbsE/",
    },
  },
  {
    slug: "decoration-interieur",
    ordre: 6,
    nom: "Décoration d’intérieur",
    titre: "Décoration d’intérieur",
    accroche: null,
    description:
      "Décoration d'intérieur sur mesure : cuisines, meubles, murs de salle de bains et tout autre espace habillés par Access Pub Com, près de Rennes.",
    introduction: [
      "Chez Access Pub Com, nous proposons des solutions sur mesure pour toutes vos envies de décoration d’intérieur. Que ce soit pour personnaliser vos cuisines, vos meubles, vos murs de salle de bains ou tout autre espace, nous sommes en capacité de réaliser toutes vos idées. Laissez libre cours à votre imagination, nous concrétiserons vos projets !",
    ],
    blocs: [],
    entrees: null,
    complement: null,
    lienExterne: null,
  },
  {
    slug: "studio-graphique",
    ordre: 7,
    nom: "Studio graphique",
    titre: "Studio graphique",
    accroche: "Vos idées, nos créations",
    description:
      "Studio graphique d'Access Pub Com : création sur mesure, modification et adaptation de vos visuels, à Servon-sur-Vilaine.",
    introduction: [
      "Pour tous vos projets graphiques, notre équipe est à votre disposition pour répondre à toutes vos demandes spécifiques.",
      "Création sur mesure, modification ou encore adaptation visuelles, nous nous engageons à vous fournir des solutions adaptées à vos besoins.",
    ],
    blocs: [],
    entrees: null,
    complement: null,
    lienExterne: null,
  },
];

export const metierParSlug = (slug: string) => metiers.find((m) => m.slug === slug);

/** Les six métiers qui ont leur propre page ; le studio vit sur l'accueil. */
export const metiersAvecPage = metiers.filter((m) => m.slug !== "studio-graphique");
