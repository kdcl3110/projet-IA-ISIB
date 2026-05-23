"""
Système de modélisation d'un réseau électrique pour l'optimisation de routage énergétique
"""

import math
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass, field
import random


@dataclass
class Noeud:
    """Représente un composant du réseau électrique"""
    id: str
    type: str  # "centrale", "poste", "consommateur"
    position: Tuple[float, float]  # coordonnées (x, y)
    tension: float  # en Volts (V, kV converti)
    capacite: float = 0.0  # en MW

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, Noeud):
            return False
        return self.id == other.id

    def __repr__(self):
        return f"Noeud({self.id}, {self.type}, {self.tension}V)"


@dataclass
class Arc:
    """Représente une ligne électrique entre deux nœuds"""
    source: Noeud
    destination: Noeud
    longueur: float  # en km
    capacite_max: float  # en MW
    charge_actuelle: float = 0.0  # en MW
    resistance: float = 0.1  # en Ohms

    def cout(self, charge_demandee: float = 10.0) -> float:
        """
        Calcule le coût de passage sur cet arc

        Combine :
        - Pertes énergétiques (effet Joule)
        - Pénalité de saturation
        - Coût de transformation de tension
        """
        # 1. Pertes énergétiques (0.3% par km)
        taux_charge = (self.charge_actuelle + charge_demandee) / self.capacite_max
        pertes = self.longueur * 0.003 * taux_charge

        # 2. Pénalité de saturation (si > 80%)
        if taux_charge > 0.8:
            penalite_sat = 10 * (taux_charge - 0.8) ** 2
        else:
            penalite_sat = 0

        # 3. Coût de transformation (si changement de tension)
        if abs(self.source.tension - self.destination.tension) > 1000:  # > 1kV de différence
            cout_transfo = 0.02
        else:
            cout_transfo = 0

        # Combinaison pondérée
        return 0.5 * pertes + 0.3 * penalite_sat + 0.2 * cout_transfo

    def __repr__(self):
        return f"Arc({self.source.id}→{self.destination.id}, {self.longueur}km)"


class Graphe:
    """Représente le réseau électrique complet"""

    def __init__(self):
        self.noeuds: List[Noeud] = []
        self.arcs: List[Arc] = []
        self.adjacence: Dict[Noeud, List[Tuple[Noeud, Arc]]] = {}
        """
            {
                Noeud_H: [(Noeud_A, Arc_H→A), (Noeud_B, Arc_H→B)],
                Noeud_A: [(Noeud_H, Arc_A→H), (Noeud_C, Arc_A→C)],
                ...
            }
        """

    def ajouter_noeud(self, noeud: Noeud):
        """Ajoute un nœud au graphe"""
        if noeud not in self.noeuds:
            self.noeuds.append(noeud)
            self.adjacence[noeud] = []

    def ajouter_arc(self, arc: Arc):
        """Ajoute un arc au graphe (bidirectionnel)"""
        self.arcs.append(arc)

        # Ajouter dans les deux sens (réseau bidirectionnel)
        if arc.source in self.adjacence:
            self.adjacence[arc.source].append((arc.destination, arc))

        # Arc inverse pour permettre le retour
        arc_inverse = Arc(
            source=arc.destination,
            destination=arc.source,
            longueur=arc.longueur,
            capacite_max=arc.capacite_max,
            charge_actuelle=arc.charge_actuelle,
            resistance=arc.resistance
        )

        if arc.destination in self.adjacence:
            self.adjacence[arc.destination].append((arc.source, arc_inverse))

    def voisins(self, noeud: Noeud) -> List[Tuple[Noeud, Arc]]:
        """Retourne les voisins d'un nœud avec les arcs correspondants"""
        return self.adjacence.get(noeud, [])

    def distance_euclidienne(self, n1: Noeud, n2: Noeud) -> float:
        """Calcule la distance euclidienne entre deux nœuds"""
        x1, y1 = n1.position
        x2, y2 = n2.position
        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

    def heuristique_admissible(self, noeud: Noeud, cible: Noeud) -> float:
        """
        Heuristique admissible pour A*

        Sous-estime le coût réel restant en utilisant :
        - Le taux de charge minimal du réseau (borne inférieure des pertes)
        - Le coefficient pondéré réel : 0.5 (poids) * 0.003 (perte/km) = 0.0015
        - Le coût pondéré réel de transformation : 0.2 (poids) * 0.02 = 0.004
        - La distance euclidienne (plus court chemin géométrique)
        - On ignore la saturation (≥ 0, donc ignorer sous-estime)
        """
        # Taux de charge minimal du réseau (calculé une seule fois, mis en cache)
        if not hasattr(self, '_min_taux_charge'):
            self._min_taux_charge = min(
                (arc.charge_actuelle + 10.0) / arc.capacite_max
                for arc in self.arcs
            ) if self.arcs else 0

        # Distance euclidienne (≤ distance réelle du chemin)
        distance = self.distance_euclidienne(noeud, cible)
        # Coût minimal par km = 0.5 * 0.003 * min_taux_charge
        h_distance = distance * 0.5 * 0.003 * self._min_taux_charge

        # Nombre minimal de transformations nécessaires
        diff_tension = abs(noeud.tension - cible.tension)
        if diff_tension > 1000:
            nb_transfo_min = max(1, int(math.log10(diff_tension / 1000)))
            # Coût pondéré réel d'une transformation = 0.2 * 0.02
            h_transfo = nb_transfo_min * 0.2 * 0.02
        else:
            h_transfo = 0

        return h_distance + h_transfo

    def cout_chemin(self, chemin: List[Noeud]) -> float:
        """Calcule le coût total d'un chemin"""
        if len(chemin) < 2:
            return 0.0

        cout_total = 0.0
        for i in range(len(chemin) - 1):
            noeud_actuel = chemin[i]
            noeud_suivant = chemin[i + 1]

            # Trouver l'arc correspondant
            for voisin, arc in self.voisins(noeud_actuel):
                if voisin == noeud_suivant:
                    cout_total += arc.cout()
                    break

        return cout_total

    def get_noeud_by_id(self, id: str) -> Optional[Noeud]:
        """Récupère un nœud par son identifiant"""
        for noeud in self.noeuds:
            if noeud.id == id:
                return noeud
        return None


def creer_reseau_complexe() -> Graphe:
    """
    Crée un réseau électrique complexe et réaliste

    Structure :
    - 5 centrales de production (nucléaire, solaire, hydro, éolien, gaz)
    - 8 postes haute tension  (220 kV – backbone)
    - 16 postes moyenne tension (63 kV – distribution régionale)
    - 12 postes basse tension  (20 kV – distribution locale)
    - 10 consommateurs         (usines, villes, hôpitaux, data-center …)
    = 51 nœuds, ~105 arcs

    Le réseau comporte volontairement :
    - des lignes très chargées (saturation → pénalité) pour piéger greedy/hill-climbing
    - des chemins courts géographiquement mais coûteux (charge élevée)
    - des détours longs mais peu chargés (favorisés par A*)
    - des culs-de-sac relatifs pour gonfler l'exploration de BFS
    """
    g = Graphe()

    # =================================================================
    #  CENTRALES DE PRODUCTION  (5)
    # =================================================================
    C1 = Noeud("C1_Nuclear",  "centrale", (50,  500), 400000, 1400)
    C2 = Noeud("C2_Solar",    "centrale", (550, 480), 220000, 400)
    C3 = Noeud("C3_Hydro",    "centrale", (80,  60),  350000, 900)
    C4 = Noeud("C4_Wind",     "centrale", (580, 180), 220000, 250)
    C5 = Noeud("C5_Gas",      "centrale", (300, 560), 380000, 600)

    for n in [C1, C2, C3, C4, C5]:
        g.ajouter_noeud(n)

    # =================================================================
    #  POSTES HAUTE TENSION 220 kV  (8)  –  backbone
    # =================================================================
    HT1 = Noeud("P_HT1", "poste", (140, 430), 220000, 900)
    HT2 = Noeud("P_HT2", "poste", (300, 440), 220000, 700)
    HT3 = Noeud("P_HT3", "poste", (460, 410), 220000, 600)
    HT4 = Noeud("P_HT4", "poste", (180, 300), 220000, 800)
    HT5 = Noeud("P_HT5", "poste", (340, 320), 220000, 650)
    HT6 = Noeud("P_HT6", "poste", (500, 310), 220000, 550)
    HT7 = Noeud("P_HT7", "poste", (160, 160), 220000, 700)
    HT8 = Noeud("P_HT8", "poste", (420, 180), 220000, 500)

    for n in [HT1, HT2, HT3, HT4, HT5, HT6, HT7, HT8]:
        g.ajouter_noeud(n)

    # =================================================================
    #  POSTES MOYENNE TENSION 63 kV  (16)  –  distribution régionale
    # =================================================================
    MT01 = Noeud("P_MT01", "poste", (100, 370), 63000, 350)
    MT02 = Noeud("P_MT02", "poste", (220, 380), 63000, 300)
    MT03 = Noeud("P_MT03", "poste", (380, 370), 63000, 400)
    MT04 = Noeud("P_MT04", "poste", (120, 260), 63000, 280)
    MT05 = Noeud("P_MT05", "poste", (260, 270), 63000, 320)
    MT06 = Noeud("P_MT06", "poste", (400, 280), 63000, 350)
    MT07 = Noeud("P_MT07", "poste", (540, 260), 63000, 250)
    MT08 = Noeud("P_MT08", "poste", (100, 200), 63000, 300)
    MT09 = Noeud("P_MT09", "poste", (240, 200), 63000, 380)
    MT10 = Noeud("P_MT10", "poste", (350, 240), 63000, 420)
    MT11 = Noeud("P_MT11", "poste", (480, 230), 63000, 300)
    MT12 = Noeud("P_MT12", "poste", (140, 120), 63000, 280)
    MT13 = Noeud("P_MT13", "poste", (280, 140), 63000, 350)
    MT14 = Noeud("P_MT14", "poste", (420, 130), 63000, 300)
    MT15 = Noeud("P_MT15", "poste", (520, 140), 63000, 250)
    MT16 = Noeud("P_MT16", "poste", (200, 100), 63000, 320)

    for n in [MT01, MT02, MT03, MT04, MT05, MT06, MT07, MT08,
              MT09, MT10, MT11, MT12, MT13, MT14, MT15, MT16]:
        g.ajouter_noeud(n)

    # =================================================================
    #  POSTES BASSE TENSION 20 kV  (12)  –  distribution locale
    # =================================================================
    BT01 = Noeud("P_BT01", "poste", (80,  320), 20000, 180)
    BT02 = Noeud("P_BT02", "poste", (200, 340), 20000, 150)
    BT03 = Noeud("P_BT03", "poste", (320, 340), 20000, 200)
    BT04 = Noeud("P_BT04", "poste", (440, 340), 20000, 170)
    BT05 = Noeud("P_BT05", "poste", (160, 230), 20000, 190)
    BT06 = Noeud("P_BT06", "poste", (300, 210), 20000, 160)
    BT07 = Noeud("P_BT07", "poste", (450, 200), 20000, 180)
    BT08 = Noeud("P_BT08", "poste", (120, 140), 20000, 150)
    BT09 = Noeud("P_BT09", "poste", (250, 130), 20000, 200)
    BT10 = Noeud("P_BT10", "poste", (380, 120), 20000, 170)
    BT11 = Noeud("P_BT11", "poste", (500, 170), 20000, 140)
    BT12 = Noeud("P_BT12", "poste", (340, 80),  20000, 160)

    for n in [BT01, BT02, BT03, BT04, BT05, BT06, BT07, BT08,
              BT09, BT10, BT11, BT12]:
        g.ajouter_noeud(n)

    # =================================================================
    #  CONSOMMATEURS  (10)
    # =================================================================
    K1  = Noeud("CONS_Usine1",     "consommateur", (60,  280), 230, 120)
    K2  = Noeud("CONS_Usine2",     "consommateur", (440, 100), 230, 90)
    K3  = Noeud("CONS_Ville1",     "consommateur", (180, 60),  230, 100)
    K4  = Noeud("CONS_Ville2",     "consommateur", (350, 50),  230, 110)
    K5  = Noeud("CONS_Ville3",     "consommateur", (530, 90),  230, 80)
    K6  = Noeud("CONS_Hopital1",   "consommateur", (70,  170), 230, 40)
    K7  = Noeud("CONS_Hopital2",   "consommateur", (300, 150), 230, 50)
    K8  = Noeud("CONS_DataCenter", "consommateur", (460, 60),  230, 70)
    K9  = Noeud("CONS_Campus",     "consommateur", (160, 50),  230, 60)
    K10 = Noeud("CONS_Quartier",   "consommateur", (240, 50),  230, 45)

    for n in [K1, K2, K3, K4, K5, K6, K7, K8, K9, K10]:
        g.ajouter_noeud(n)

    # =================================================================
    #  ARCS  –  Centrales → Postes HT                       (~12)
    #
    #  Principe : les lignes directes/courtes sont surchargées,
    #  les détours longs sont quasi-vides.
    # =================================================================
    # C1 Nuclear (nord-ouest)
    g.ajouter_arc(Arc(C1, HT1, 90,  600,  510))      # SATURÉ 87% – piège !
    g.ajouter_arc(Arc(C1, HT2, 160, 900,  100))      # long mais très libre (12%)
    g.ajouter_arc(Arc(C1, HT4, 210, 800,  60))       # détour sud, quasi-vide (9%)

    # C2 Solar (nord-est)
    g.ajouter_arc(Arc(C2, HT3, 80,  500,  430))      # SATURÉ 88%
    g.ajouter_arc(Arc(C2, HT6, 180, 600,  30))       # long mais quasi-vide (7%)

    # C3 Hydro (sud-ouest)
    g.ajouter_arc(Arc(C3, HT7, 120, 500,  440))      # SATURÉ 90%
    g.ajouter_arc(Arc(C3, HT4, 260, 700,  40))       # très long mais vide (7%)

    # C4 Wind (est)
    g.ajouter_arc(Arc(C4, HT6, 150, 350,  280))      # SATURÉ 83%
    g.ajouter_arc(Arc(C4, HT8, 160, 500,  30))       # long, quasi-vide (8%)

    # C5 Gas (nord-centre)
    g.ajouter_arc(Arc(C5, HT2, 130, 400,  340))      # SATURÉ 88%
    g.ajouter_arc(Arc(C5, HT1, 180, 600,  50))       # détour, quasi-vide (10%)
    g.ajouter_arc(Arc(C5, HT5, 250, 500,  20))       # très long mais quasi-vide (6%)

    # =================================================================
    #  ARCS  –  Interconnexions HT ↔ HT                     (~13)
    #
    #  Dorsale du réseau. Lignes directes centre = saturées,
    #  contournements périphériques = libres.
    # =================================================================
    g.ajouter_arc(Arc(HT1, HT2, 170, 500, 450))      # SATURÉ 92% – dorsale N
    g.ajouter_arc(Arc(HT2, HT3, 170, 550, 60))       # libre (13%)
    g.ajouter_arc(Arc(HT1, HT4, 140, 600, 50))       # libre (10%)
    g.ajouter_arc(Arc(HT2, HT5, 130, 400, 350))      # SATURÉ 90% – centre
    g.ajouter_arc(Arc(HT3, HT6, 110, 480, 30))       # libre (8%)
    g.ajouter_arc(Arc(HT4, HT5, 160, 350, 300))      # SATURÉ 89% – diagonale
    g.ajouter_arc(Arc(HT5, HT6, 170, 400, 340))      # SATURÉ 88%
    g.ajouter_arc(Arc(HT4, HT7, 140, 700, 40))       # libre (7%)
    g.ajouter_arc(Arc(HT5, HT8, 160, 300, 260))      # SATURÉ 90%
    g.ajouter_arc(Arc(HT6, HT8, 150, 500, 30))       # libre (8%)
    g.ajouter_arc(Arc(HT7, HT8, 280, 600, 20))       # long transversal, vide (5%)
    g.ajouter_arc(Arc(HT3, HT5, 150, 350, 290))      # SATURÉ 86%
    g.ajouter_arc(Arc(HT2, HT4, 180, 400, 350))      # SATURÉ 90%

    # =================================================================
    #  ARCS  –  Postes HT → Postes MT                       (~22)
    #
    #  Descente de tension. Chemins "naturels" (courts) = chargés,
    #  raccordements alternatifs = plus longs mais libres.
    # =================================================================
    g.ajouter_arc(Arc(HT1, MT01, 70,  300, 260))      # SATURÉ 90%
    g.ajouter_arc(Arc(HT1, MT02, 60,  400, 30))       # libre (10%)
    g.ajouter_arc(Arc(HT2, MT02, 85,  250, 220))      # SATURÉ 92%
    g.ajouter_arc(Arc(HT2, MT03, 75,  500, 40))       # libre (10%)
    g.ajouter_arc(Arc(HT3, MT03, 90,  300, 250))      # SATURÉ 87%
    g.ajouter_arc(Arc(HT3, MT06, 140, 500, 25))       # long, quasi-vide (7%)
    g.ajouter_arc(Arc(HT4, MT04, 50,  250, 210))      # SATURÉ 88%
    g.ajouter_arc(Arc(HT4, MT05, 60,  450, 30))       # libre (9%)
    g.ajouter_arc(Arc(HT4, MT08, 110, 400, 25))       # libre (9%)
    g.ajouter_arc(Arc(HT5, MT05, 90,  300, 260))      # SATURÉ 90%
    g.ajouter_arc(Arc(HT5, MT10, 80,  500, 35))       # libre (9%)
    g.ajouter_arc(Arc(HT5, MT06, 70,  250, 215))      # SATURÉ 90%
    g.ajouter_arc(Arc(HT6, MT06, 100, 500, 25))       # libre (7%)
    g.ajouter_arc(Arc(HT6, MT07, 60,  350, 290))      # SATURÉ 86%
    g.ajouter_arc(Arc(HT6, MT11, 90,  400, 20))       # libre (8%)
    g.ajouter_arc(Arc(HT7, MT08, 50,  300, 260))      # SATURÉ 90%
    g.ajouter_arc(Arc(HT7, MT12, 45,  400, 20))       # libre (8%)
    g.ajouter_arc(Arc(HT7, MT16, 70,  350, 15))       # libre (7%)
    g.ajouter_arc(Arc(HT8, MT14, 55,  300, 255))      # SATURÉ 88%
    g.ajouter_arc(Arc(HT8, MT10, 80,  450, 20))       # libre (7%)
    g.ajouter_arc(Arc(HT8, MT11, 65,  500, 25))       # libre (7%)
    g.ajouter_arc(Arc(HT8, MT15, 110, 400, 15))       # libre (6%)

    # =================================================================
    #  ARCS  –  Interconnexions MT ↔ MT                      (~18)
    #
    #  Maillage régional. Chemins directs centre = congestionnés,
    #  contournements = libres.
    # =================================================================
    g.ajouter_arc(Arc(MT01, MT02, 130, 200, 170))     # SATURÉ 90%
    g.ajouter_arc(Arc(MT01, MT04, 110, 300, 20))      # libre (10%)
    g.ajouter_arc(Arc(MT02, MT05, 115, 200, 175))     # SATURÉ 93%
    g.ajouter_arc(Arc(MT03, MT06, 95,  250, 210))     # SATURÉ 88%
    g.ajouter_arc(Arc(MT04, MT08, 65,  300, 20))      # libre (10%)
    g.ajouter_arc(Arc(MT05, MT09, 75,  400, 15))      # libre (6%)
    g.ajouter_arc(Arc(MT05, MT10, 95,  200, 170))     # SATURÉ 90%
    g.ajouter_arc(Arc(MT06, MT10, 60,  200, 175))     # SATURÉ 93%
    g.ajouter_arc(Arc(MT06, MT07, 140, 350, 20))      # libre (9%)
    g.ajouter_arc(Arc(MT07, MT11, 70,  300, 15))      # libre (8%)
    g.ajouter_arc(Arc(MT08, MT09, 140, 350, 20))      # libre (9%)
    g.ajouter_arc(Arc(MT09, MT13, 70,  250, 210))     # SATURÉ 88%
    g.ajouter_arc(Arc(MT10, MT14, 120, 200, 170))     # SATURÉ 90%
    g.ajouter_arc(Arc(MT11, MT15, 100, 350, 15))      # libre (7%)
    g.ajouter_arc(Arc(MT12, MT16, 65,  300, 15))      # libre (8%)
    g.ajouter_arc(Arc(MT13, MT14, 140, 200, 175))     # SATURÉ 93%
    g.ajouter_arc(Arc(MT13, MT16, 90,  350, 20))      # libre (9%)
    g.ajouter_arc(Arc(MT14, MT15, 100, 200, 170))     # SATURÉ 90%

    # =================================================================
    #  ARCS  –  Postes MT → Postes BT                       (~20)
    #
    #  Dernière descente. Un chemin par poste BT est saturé,
    #  l'autre est libre mais plus long.
    # =================================================================
    g.ajouter_arc(Arc(MT01, BT01, 55, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT02, BT02, 50, 200, 15))       # libre (13%)
    g.ajouter_arc(Arc(MT03, BT03, 60, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT06, BT04, 70, 150, 125))      # SATURÉ 90%
    g.ajouter_arc(Arc(MT04, BT05, 50, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT05, BT05, 110, 250, 15))      # libre (10%)
    g.ajouter_arc(Arc(MT09, BT06, 60, 150, 125))      # SATURÉ 90%
    g.ajouter_arc(Arc(MT10, BT06, 55, 250, 15))       # libre (10%)
    g.ajouter_arc(Arc(MT10, BT07, 110, 250, 15))      # libre (10%)
    g.ajouter_arc(Arc(MT11, BT07, 45, 150, 125))      # SATURÉ 90%
    g.ajouter_arc(Arc(MT08, BT08, 65, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT12, BT08, 30, 200, 15))       # libre (13%)
    g.ajouter_arc(Arc(MT13, BT09, 35, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT16, BT09, 55, 250, 15))       # libre (10%)
    g.ajouter_arc(Arc(MT14, BT10, 40, 150, 130))      # SATURÉ 93%
    g.ajouter_arc(Arc(MT13, BT10, 105, 250, 15))      # libre (10%)
    g.ajouter_arc(Arc(MT15, BT11, 35, 150, 125))      # SATURÉ 90%
    g.ajouter_arc(Arc(MT14, BT12, 95, 250, 15))       # libre (10%)
    g.ajouter_arc(Arc(MT13, BT12, 80, 200, 15))       # libre (13%)
    g.ajouter_arc(Arc(MT11, BT11, 65, 250, 15))       # libre (10%)

    # =================================================================
    #  ARCS  –  Interconnexions BT ↔ BT (redondance locale)  (~8)
    # =================================================================
    g.ajouter_arc(Arc(BT01, BT02, 130, 120, 100))     # SATURÉ 92%
    g.ajouter_arc(Arc(BT02, BT03, 120, 160, 15))      # libre (16%)
    g.ajouter_arc(Arc(BT03, BT04, 120, 120, 100))     # SATURÉ 92%
    g.ajouter_arc(Arc(BT05, BT06, 150, 140, 10))      # libre (14%)
    g.ajouter_arc(Arc(BT06, BT07, 150, 120, 100))     # SATURÉ 92%
    g.ajouter_arc(Arc(BT08, BT09, 130, 150, 10))      # libre (13%)
    g.ajouter_arc(Arc(BT09, BT10, 130, 120, 105))     # SATURÉ 96%
    g.ajouter_arc(Arc(BT10, BT11, 130, 180, 10))      # libre (11%)

    # =================================================================
    #  ARCS  –  Vers consommateurs                           (~25)
    #
    #  Chaque consommateur a un accès direct court+saturé
    #  et un accès indirect long+libre.
    # =================================================================
    # CONS_Usine1 (sud-ouest)
    g.ajouter_arc(Arc(BT01, K1, 60,  100, 85))        # SATURÉ 95%
    g.ajouter_arc(Arc(MT04, K1, 45,  120, 100))       # SATURÉ 92%
    g.ajouter_arc(Arc(BT05, K1, 110, 200, 10))        # libre (10%)

    # CONS_Usine2 (sud-est)
    g.ajouter_arc(Arc(BT10, K2, 65,  100, 85))        # SATURÉ 95%
    g.ajouter_arc(Arc(MT14, K2, 40,  120, 100))       # SATURÉ 92%
    g.ajouter_arc(Arc(BT07, K2, 100, 200, 10))        # libre (10%)

    # CONS_Ville1 (sud-ouest)
    g.ajouter_arc(Arc(BT08, K3, 80,  100, 82))        # SATURÉ 92%
    g.ajouter_arc(Arc(MT16, K3, 45,  200, 10))        # libre (10%)
    g.ajouter_arc(Arc(MT12, K3, 70,  120, 100))       # SATURÉ 92%

    # CONS_Ville2 (sud-centre)
    g.ajouter_arc(Arc(BT12, K4, 30,  100, 85))        # SATURÉ 95%
    g.ajouter_arc(Arc(BT09, K4, 110, 200, 10))        # libre (10%)
    g.ajouter_arc(Arc(MT13, K4, 100, 120, 100))       # SATURÉ 92%

    # CONS_Ville3 (sud-est)
    g.ajouter_arc(Arc(BT11, K5, 85,  100, 82))        # SATURÉ 92%
    g.ajouter_arc(Arc(MT15, K5, 55,  200, 10))        # libre (10%)

    # CONS_Hopital1 (sud-ouest, prioritaire)
    g.ajouter_arc(Arc(BT08, K6, 55,  100, 82))        # SATURÉ 92%
    g.ajouter_arc(Arc(MT08, K6, 40,  200, 10))        # libre (10%)
    g.ajouter_arc(Arc(MT12, K6, 80,  120, 100))       # SATURÉ 92%

    # CONS_Hopital2 (centre-sud)
    g.ajouter_arc(Arc(BT06, K7, 60,  100, 82))        # SATURÉ 92%
    g.ajouter_arc(Arc(BT09, K7, 50,  200, 10))        # libre (10%)
    g.ajouter_arc(Arc(MT09, K7, 70,  120, 100))       # SATURÉ 92%

    # CONS_DataCenter (extrême sud-est)
    g.ajouter_arc(Arc(BT10, K8, 95,  100, 85))        # SATURÉ 95%
    g.ajouter_arc(Arc(MT14, K8, 80,  120, 100))       # SATURÉ 92%
    g.ajouter_arc(Arc(BT12, K8, 130, 200, 10))        # libre (10%) – long détour

    # CONS_Campus (sud-ouest)
    g.ajouter_arc(Arc(BT08, K9, 95,  100, 82))        # SATURÉ 92%
    g.ajouter_arc(Arc(MT16, K9, 55,  200, 10))        # libre (10%)

    # CONS_Quartier (sud-centre)
    g.ajouter_arc(Arc(BT09, K10, 80,  100, 82))       # SATURÉ 92%
    g.ajouter_arc(Arc(MT16, K10, 55,  200, 10))       # libre (10%)

    return g


if __name__ == "__main__":
    reseau = creer_reseau_complexe()
    print(f"Réseau créé avec succès !")
    print(f"Nombre de nœuds : {len(reseau.noeuds)}")
    print(f"Nombre d'arcs : {len(reseau.arcs)}")

    source = reseau.get_noeud_by_id("C1_Nuclear")
    cible = reseau.get_noeud_by_id("CONS_DataCenter")

    print(f"\nSource : {source}")
    print(f"Cible  : {cible}")
    print(f"Distance euclidienne : {reseau.distance_euclidienne(source, cible):.2f} km")
    print(f"Heuristique admissible : {reseau.heuristique_admissible(source, cible):.4f}")
