/**
 * Inventaire des médias de l'ancien site, relevé le 17/09/2026 : dimensions
 * lues dans les octets de chaque fichier, emplacement d'origine ramené à un
 * métier et à un rôle. Aucune photo n'est décrite ici : les textes
 * alternatifs sont dans `medias-descriptions.ts`.
 *
 * `nom` est le nom de base sans extension, commun à l'original distant et à
 * la version locale produite par `npm run medias` (public/medias/<nom>.webp).
 */
import type { SlugMetier } from "./types";

export type FormatMedia = "paysage" | "portrait" | "carre";

export type RoleMedia =
  | "logo"
  | "hero"
  | "couverture"
  | "devise"
  | "vignette"
  | "galerie"
  | "avant"
  | "apres";

export type EntreeMedia = {
  fichier: string;
  nom: string;
  source: string;
  largeur: number;
  hauteur: number;
  format: FormatMedia;
  metier: SlugMetier | "accueil" | "identite";
  role: RoleMedia;
  ordre: number;
  /** Raison pour laquelle le fichier n'est pas servi tel quel. */
  exclu?: string;
};

export const inventaire: EntreeMedia[] = [
  { fichier: "logo-apc-png-v2.png", nom: "logo-apc-png-v2", source: "https://accesspubcom.fr/wp-content/uploads/2024/10/logo-apc-png-v2.png", largeur: 12463, hauteur: 8779, format: "paysage", metier: "identite", role: "logo", ordre: 1 },
  { fichier: "cropped-logo.png", nom: "cropped-logo", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/cropped-logo.png", largeur: 1784, hauteur: 1784, format: "carre", metier: "identite", role: "logo", ordre: 2 },
  { fichier: "gorille.jpeg", nom: "gorille", source: "https://accesspubcom.fr/wp-content/uploads/2024/10/gorille.jpeg", largeur: 6587, hauteur: 4391, format: "paysage", metier: "accueil", role: "hero", ordre: 1 },
  { fichier: "image00019.jpeg", nom: "image00019", source: "https://accesspubcom.fr/wp-content/uploads/2024/10/image00019.jpeg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "accueil", role: "couverture", ordre: 1 },
  { fichier: "photo-atelier.jpg", nom: "photo-atelier", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/photo-atelier.jpg", largeur: 4895, hauteur: 3574, format: "paysage", metier: "accueil", role: "couverture", ordre: 2 },
  { fichier: "img_3299.jpg", nom: "img_3299", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3299.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "accueil", role: "couverture", ordre: 3 },
  { fichier: "img_7895.jpg", nom: "img_7895", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_7895.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "accueil", role: "devise", ordre: 1 },
  { fichier: "img_8253.jpg", nom: "img_8253", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_8253.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "accueil", role: "devise", ordre: 2 },
  { fichier: "img_3919.jpg", nom: "img_3919", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3919.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "accueil", role: "devise", ordre: 3 },
  { fichier: "image00007-edited.jpeg", nom: "image00007-edited", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/image00007-edited.jpeg", largeur: 3024, hauteur: 2268, format: "paysage", metier: "enseignes", role: "vignette", ordre: 1 },
  { fichier: "image00040.jpeg", nom: "image00040", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/image00040.jpeg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "signaletique", role: "vignette", ordre: 1 },
  { fichier: "img_9232.jpg", nom: "img_9232", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_9232.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "vignette", ordre: 1 },
  { fichier: "image00031-edited.jpeg", nom: "image00031-edited", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/image00031-edited.jpeg", largeur: 3024, hauteur: 2268, format: "paysage", metier: "textiles", role: "vignette", ordre: 1 },
  { fichier: "img_0623-2-edited.jpg", nom: "img_0623-2-edited", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_0623-2-edited.jpg", largeur: 3417, hauteur: 2563, format: "paysage", metier: "imprimerie-objets-publicitaires", role: "vignette", ordre: 1 },
  { fichier: "image00055-edited.jpeg", nom: "image00055-edited", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/image00055-edited.jpeg", largeur: 3009, hauteur: 2257, format: "paysage", metier: "decoration-interieur", role: "vignette", ordre: 1 },
  { fichier: "img_1222.jpg", nom: "img_1222", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_1222.jpg", largeur: 1170, hauteur: 1711, format: "portrait", metier: "enseignes", role: "couverture", ordre: 1 },
  { fichier: "image00036-663566470-e1733843529174.jpeg", nom: "image00036-663566470-e1733843529174", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00036-663566470-e1733843529174.jpeg", largeur: 2759, hauteur: 2838, format: "carre", metier: "enseignes", role: "couverture", ordre: 2 },
  { fichier: "img_3411.jpg", nom: "img_3411", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3411.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "enseignes", role: "galerie", ordre: 1 },
  { fichier: "image00007-1-1719741741-e1733842928416.jpeg", nom: "image00007-1-1719741741-e1733842928416", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00007-1-1719741741-e1733842928416.jpeg", largeur: 2072, hauteur: 2072, format: "carre", metier: "enseignes", role: "galerie", ordre: 2 },
  { fichier: "img_3133-1.jpg", nom: "img_3133-1", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3133-1.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "enseignes", role: "galerie", ordre: 3 },
  { fichier: "image00008-1-1843227152-e1733843306136.jpeg", nom: "image00008-1-1843227152-e1733843306136", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00008-1-1843227152-e1733843306136.jpeg", largeur: 2794, hauteur: 2683, format: "carre", metier: "enseignes", role: "galerie", ordre: 4 },
  { fichier: "image00057-114339734-e1733843252312.jpeg", nom: "image00057-114339734-e1733843252312", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00057-114339734-e1733843252312.jpeg", largeur: 2941, hauteur: 2941, format: "carre", metier: "enseignes", role: "galerie", ordre: 5 },
  { fichier: "image00019-2231650197-e1733843268757.jpeg", nom: "image00019-2231650197-e1733843268757", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00019-2231650197-e1733843268757.jpeg", largeur: 3022, hauteur: 3022, format: "carre", metier: "enseignes", role: "galerie", ordre: 6 },
  { fichier: "image00035-3196348732-e1733843183711.jpeg", nom: "image00035-3196348732-e1733843183711", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00035-3196348732-e1733843183711.jpeg", largeur: 2279, hauteur: 2279, format: "carre", metier: "enseignes", role: "galerie", ordre: 7 },
  { fichier: "img_f3596ea74d88-1-2314629034-e1733843381323.jpeg", nom: "img_f3596ea74d88-1-2314629034-e1733843381323", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_f3596ea74d88-1-2314629034-e1733843381323.jpeg", largeur: 1074, hauteur: 1074, format: "carre", metier: "enseignes", role: "galerie", ordre: 8 },
  { fichier: "img_4630-1-1785524564-e1736934066865.jpg", nom: "img_4630-1-1785524564-e1736934066865", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4630-1-1785524564-e1736934066865.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "enseignes", role: "galerie", ordre: 9 },
  { fichier: "mademoisell-b-plaque-alu.jpeg", nom: "enseigne-plaque-aluminium", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/mademoisell-b-plaque-alu.jpeg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "enseignes", role: "galerie", ordre: 10 },
  { fichier: "afficher-les-photos-recentes-1780499747-e1736933529208.jpeg", nom: "afficher-les-photos-recentes-1780499747-e1736933529208", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/afficher-les-photos-recentes-1780499747-e1736933529208.jpeg", largeur: 1170, hauteur: 1170, format: "carre", metier: "enseignes", role: "galerie", ordre: 11 },
  { fichier: "img_0027-1.jpg", nom: "img_0027-1", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0027-1.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "enseignes", role: "galerie", ordre: 12 },
  { fichier: "image00058.jpeg", nom: "image00058", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00058.jpeg", largeur: 3157, hauteur: 2838, format: "carre", metier: "signaletique", role: "couverture", ordre: 1 },
  { fichier: "image00044-1-3953460259-e1733847190896.jpeg", nom: "image00044-1-3953460259-e1733847190896", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00044-1-3953460259-e1733847190896.jpeg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "couverture", ordre: 2 },
  { fichier: "image00051-4021488291-e1733847994368.jpeg", nom: "image00051-4021488291-e1733847994368", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00051-4021488291-e1733847994368.jpeg", largeur: 2880, hauteur: 2880, format: "carre", metier: "signaletique", role: "galerie", ordre: 1 },
  { fichier: "image00045-4056285179-e1733848036684.jpeg", nom: "image00045-4056285179-e1733848036684", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00045-4056285179-e1733848036684.jpeg", largeur: 2514, hauteur: 2514, format: "carre", metier: "signaletique", role: "galerie", ordre: 2 },
  { fichier: "image00027-1234254161-e1733848125843.jpeg", nom: "image00027-1234254161-e1733848125843", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00027-1234254161-e1733848125843.jpeg", largeur: 3022, hauteur: 3022, format: "carre", metier: "signaletique", role: "galerie", ordre: 3 },
  { fichier: "img_3992-3760356174-e1733848134392.jpg", nom: "img_3992-3760356174-e1733848134392", source: "https://accesspubcom.fr/wp-content/uploads/2024/11/img_3992-3760356174-e1733848134392.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "galerie", ordre: 4 },
  { fichier: "img_9809-3360527324-e1736933576503.jpg", nom: "img_9809-3360527324-e1736933576503", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_9809-3360527324-e1736933576503.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "galerie", ordre: 5 },
  { fichier: "barber-street-tapi-2402862380-e1736933913873.jpg", nom: "signaletique-tapis-entree", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/barber-street-tapi-2402862380-e1736933913873.jpg", largeur: 1169, hauteur: 1169, format: "carre", metier: "signaletique", role: "galerie", ordre: 6 },
  { fichier: "img_3394-81157037-e1736938354969.jpg", nom: "img_3394-81157037-e1736938354969", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3394-81157037-e1736938354969.jpg", largeur: 2362, hauteur: 2362, format: "carre", metier: "signaletique", role: "galerie", ordre: 7 },
  { fichier: "franckmotos-et-loisirs-et-nature-614726675-e1736933893589.jpg", nom: "signaletique-vitrines-doubles", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/franckmotos-et-loisirs-et-nature-614726675-e1736933893589.jpg", largeur: 2006, hauteur: 2006, format: "carre", metier: "signaletique", role: "galerie", ordre: 8 },
  { fichier: "img_4800-2-1591783777-e1736933661933.jpg", nom: "img_4800-2-1591783777-e1736933661933", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4800-2-1591783777-e1736933661933.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "galerie", ordre: 9 },
  { fichier: "img_9861-2-3336017748-e1736938266481.jpg", nom: "img_9861-2-3336017748-e1736938266481", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_9861-2-3336017748-e1736938266481.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "galerie", ordre: 10 },
  { fichier: "img_5177-632532011-e1736938315303.jpg", nom: "img_5177-632532011-e1736938315303", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_5177-632532011-e1736938315303.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "signaletique", role: "galerie", ordre: 11 },
  { fichier: "img_7361.jpg", nom: "img_7361", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_7361.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "signaletique", role: "galerie", ordre: 12 },
  { fichier: "img_3862.jpg", nom: "img_3862", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3862.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "avant", ordre: 1 },
  { fichier: "img_3954-1.jpg", nom: "img_3954-1", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3954-1.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "apres", ordre: 1 },
  { fichier: "image00005.jpeg", nom: "image00005", source: "https://accesspubcom.fr/wp-content/uploads/2024/10/image00005.jpeg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 1 },
  { fichier: "b66e5f14-eab9-43bb-8c39-72980b2d0e55.jpg", nom: "b66e5f14-eab9-43bb-8c39-72980b2d0e55", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/b66e5f14-eab9-43bb-8c39-72980b2d0e55.jpg", largeur: 1440, hauteur: 1080, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 2 },
  { fichier: "img_4129.jpg", nom: "img_4129", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4129.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 3 },
  { fichier: "image00021.jpeg", nom: "image00021", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00021.jpeg", largeur: 1440, hauteur: 1080, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 4 },
  { fichier: "image00047.jpeg", nom: "image00047", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00047.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 5 },
  { fichier: "img_0355.jpg", nom: "img_0355", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0355.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 6 },
  { fichier: "img_3367.jpg", nom: "img_3367", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3367.jpg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 7 },
  { fichier: "img_3401.jpg", nom: "img_3401", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3401.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 8 },
  { fichier: "img_3406.jpg", nom: "img_3406", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3406.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 9 },
  { fichier: "img_3970.jpg", nom: "img_3970", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3970.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 10 },
  { fichier: "img_9281-1.jpg", nom: "img_9281-1", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_9281-1.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 11 },
  { fichier: "image00041-4138220514-e1736937721347.jpeg", nom: "image00041-4138220514-e1736937721347", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00041-4138220514-e1736937721347.jpeg", largeur: 3024, hauteur: 1701, format: "paysage", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 12 },
  { fichier: "img_0471-2.jpg", nom: "img_0471-2", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0471-2.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 13 },
  { fichier: "img_0463.jpg", nom: "img_0463", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0463.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 14 },
  { fichier: "img_0254.jpg", nom: "img_0254", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0254.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 15 },
  { fichier: "img_0274.jpg", nom: "img_0274", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_0274.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "covering-marquage-publicitaire", role: "galerie", ordre: 16 },
  { fichier: "img_9950.jpg", nom: "img_9950", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_9950.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "couverture", ordre: 1 },
  { fichier: "img_3099.jpg", nom: "img_3099", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3099.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "couverture", ordre: 2 },
  { fichier: "img_6099.jpg", nom: "img_6099", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_6099.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "couverture", ordre: 3 },
  { fichier: "img_7270.jpg", nom: "img_7270", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_7270.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "couverture", ordre: 4 },
  { fichier: "img_6086.jpg", nom: "img_6086", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_6086.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 1 },
  { fichier: "674a4b77-c9b0-4735-8cf9-03d8f2f42dd5.jpg", nom: "674a4b77-c9b0-4735-8cf9-03d8f2f42dd5", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/674a4b77-c9b0-4735-8cf9-03d8f2f42dd5.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "textiles", role: "galerie", ordre: 2 },
  { fichier: "img_3722.jpg", nom: "img_3722", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3722.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 3 },
  { fichier: "img_2658.jpg", nom: "img_2658", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_2658.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 4 },
  { fichier: "img_2819.jpg", nom: "img_2819", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_2819.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 5 },
  { fichier: "img_9169.jpg", nom: "img_9169", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_9169.jpg", largeur: 3024, hauteur: 3024, format: "carre", metier: "textiles", role: "galerie", ordre: 6 },
  { fichier: "img_3843-592011170-e1736940765392.jpg", nom: "img_3843-592011170-e1736940765392", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3843-592011170-e1736940765392.jpg", largeur: 2749, hauteur: 2966, format: "carre", metier: "textiles", role: "galerie", ordre: 7 },
  { fichier: "img_3079.jpg", nom: "img_3079", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_3079.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 8 },
  { fichier: "image00049.jpeg", nom: "image00049", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00049.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "textiles", role: "galerie", ordre: 9 },
  { fichier: "image00013.jpeg", nom: "image00013", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00013.jpeg", largeur: 3024, hauteur: 3024, format: "carre", metier: "textiles", role: "galerie", ordre: 10 },
  { fichier: "img_1200.jpg", nom: "img_1200", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_1200.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 1 },
  { fichier: "image00004.jpeg", nom: "image00004", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00004.jpeg", largeur: 768, hauteur: 1024, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 2 },
  { fichier: "img_4094.jpg", nom: "img_4094", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4094.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 3 },
  { fichier: "img_4101.jpg", nom: "img_4101", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4101.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 4 },
  { fichier: "img_4098.jpg", nom: "img_4098", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4098.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 5 },
  { fichier: "image00011-1.jpeg", nom: "image00011-1", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00011-1.jpeg", largeur: 4032, hauteur: 3024, format: "paysage", metier: "decoration-interieur", role: "galerie", ordre: 6 },
  { fichier: "img_4104.jpg", nom: "img_4104", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4104.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 7 },
  { fichier: "img_4102.jpg", nom: "img_4102", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4102.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 8 },
  { fichier: "img_4100.jpg", nom: "img_4100", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4100.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 9 },
  { fichier: "img_4091.jpg", nom: "img_4091", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4091.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "decoration-interieur", role: "galerie", ordre: 10 },
  { fichier: "img_4139.jpg", nom: "img_4139", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4139.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "couverture", ordre: 1 },
  { fichier: "image00054.jpeg", nom: "image00054", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00054.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "couverture", ordre: 2 },
  { fichier: "img_4138.jpg", nom: "img_4138", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4138.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 1 },
  { fichier: "img_4140.jpg", nom: "img_4140", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4140.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 2 },
  { fichier: "img_4141.jpg", nom: "img_4141", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4141.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 3 },
  { fichier: "img_4137.jpg", nom: "img_4137", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/img_4137.jpg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 4 },
  { fichier: "image00002.jpeg", nom: "image00002", source: "https://accesspubcom.fr/wp-content/uploads/2025/01/image00002.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 5 },
  { fichier: "img_2278.heic", nom: "img_2278", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/img_2278.heic", largeur: 1536, hauteur: 2048, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 6, exclu: "servi en image/heic par WordPress alors que le fichier est un JPEG ; r\u00e9encod\u00e9 par scripts/importer-medias.mjs" },
  { fichier: "image00003-1.jpeg", nom: "image00003-1", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00003-1.jpeg", largeur: 1125, hauteur: 2000, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 7 },
  { fichier: "image00025.jpeg", nom: "image00025", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00025.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 8 },
  { fichier: "image00053.jpeg", nom: "image00053", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00053.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 9 },
  { fichier: "image00024.jpeg", nom: "image00024", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00024.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 10 },
  { fichier: "image00016.jpeg", nom: "image00016", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00016.jpeg", largeur: 3024, hauteur: 3024, format: "carre", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 11 },
  { fichier: "image00006.jpeg", nom: "image00006", source: "https://accesspubcom.fr/wp-content/uploads/2024/12/image00006.jpeg", largeur: 3024, hauteur: 4032, format: "portrait", metier: "imprimerie-objets-publicitaires", role: "galerie", ordre: 12 },
];
