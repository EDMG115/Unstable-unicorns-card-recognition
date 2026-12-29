"""Seguimiento de cartas entre fotogramas y estado de la partida.

Mesa para dos jugadores, vista desde arriba (cada fila es una columna de la imagen):

    A fila 1 | A fila 2 | descarte y mazo | B fila 2 | B fila 1

La fila 1 es la más cercana al jugador. El mazo está boca abajo y no se detecta.
"""

from collections import Counter

UNICORNS = {"Unicornio mágico", "Unicornio básico", "Unicornio bebé"}
A, PILE, B = ZONES = ("Jugador A", "Descarte", "Jugador B")

MATCH_CM = 4.0  # distancia máxima para considerar que es la misma carta
CONFIRM_S = 1.0  # tiempo visible antes de contar una carta
LOST_S = 4.0  # tiempo sin verla, con la mesa quieta, antes de darla por retirada
VOTE_DECAY = 0.8


class Track:
    def __init__(self, tid, card, now):
        self.id, self.first, self.hits, self.missing = tid, now, 0, 0.0
        self.votes, self.type, self.zone, self.confirmed = Counter(), None, None, False
        self.see(card)

    def see(self, card):
        self.x, self.y = card["x"], card["y"]
        self.quad, self.hue = card["quad"], card["hue"]
        self.hits += 1
        self.missing = 0.0
        for k in self.votes:
            self.votes[k] *= VOTE_DECAY
        self.votes[card["type"]] += 1

    @property
    def best(self):
        return self.votes.most_common(1)[0][0]


class Game:
    def __init__(self, board_cm=(49.5, 33.0), dividers=(0.36, 0.64), goal=7):
        self.board_cm, self.dividers, self.goal = board_cm, dividers, goal
        self.reset()

    def reset(self):
        self.tracks, self.events, self.next_id = [], [], 1
        self.last, self.winner = None, None

    def zone_of(self, x):
        return ZONES[sum(x >= d for d in self.dividers)]

    def row_of(self, x):
        """Fila 1 o 2 dentro de la zona de un jugador; None en el centro."""
        d1, d2 = self.dividers
        if x < d1:
            return 1 if x < d1 / 2 else 2
        if x >= d2:
            return 1 if x >= (1 + d2) / 2 else 2
        return None

    def log(self, now, text):
        self.events.append({"t": now, "text": text})
        del self.events[:-200]

    def _dist(self, t, c):
        dx = (t.x - c["x"]) * self.board_cm[0]
        dy = (t.y - c["y"]) * self.board_cm[1]
        return (dx * dx + dy * dy) ** 0.5

    def update(self, cards, now, busy=False):
        """busy: hay movimiento (una mano), así que no se retira ninguna carta."""
        dt = 0.0 if self.last is None else min(max(now - self.last, 0.0), 1.0)
        self.last = now

        pairs = sorted(
            (self._dist(t, c), i, j)
            for i, t in enumerate(self.tracks)
            for j, c in enumerate(cards)
        )
        used_t, used_c = set(), set()
        for d, i, j in pairs:
            if d > MATCH_CM:
                break
            if i not in used_t and j not in used_c:
                used_t.add(i)
                used_c.add(j)
                self.tracks[i].see(cards[j])
        for i, t in enumerate(self.tracks):
            if i not in used_t and not busy:
                t.missing += dt
        for j, c in enumerate(cards):
            if j not in used_c:
                self.tracks.append(Track(self.next_id, c, now))
                self.next_id += 1

        for t in list(self.tracks):
            if t not in self.tracks:
                continue  # se emparejó con otra carta en este mismo paso
            if not t.confirmed and t.hits >= 2 and now - t.first >= CONFIRM_S:
                self._confirm(t, now)
            elif t.confirmed:
                self._refresh(t, now)
        for t in list(self.tracks):
            if t.missing > (LOST_S if t.confirmed else CONFIRM_S):
                self.tracks.remove(t)
                if t.confirmed:
                    self.log(now, f"{t.zone}: se retiró {t.type}")
        self._check_winner(now)

    def _confirm(self, t, now):
        t.type, t.zone, t.confirmed = t.best, self.zone_of(t.x), True
        # Si falta una carta del mismo tipo, es ella misma en otro sitio.
        old = self._take_missing(t.type)
        if old:
            t.id = old.id
            if old.zone != t.zone:
                self.log(now, f"{t.type}: {old.zone} → {t.zone}")
        else:
            self.log(now, f"{t.zone}: entró {t.type}")

    def _take_missing(self, kind):
        """Saca del seguimiento, y devuelve, la carta de ese tipo que lleva más tiempo sin verse."""
        gone = [o for o in self.tracks if o.confirmed and o.type == kind and o.missing > 0]
        old = max(gone, key=lambda o: o.missing, default=None)
        if old:
            self.tracks.remove(old)
        return old

    def _refresh(self, t, now):
        zone = self.zone_of(t.x)
        if zone != t.zone:
            self.log(now, f"{t.type}: {t.zone} → {zone}")
            t.zone = zone
        if t.best != t.type and zone == PILE:
            # Hay otra carta encima de la pila.
            old = self._take_missing(t.best)
            self.log(now, f"{t.best}: {old.zone} → {PILE}" if old else f"{PILE}: arriba está {t.best}")
            t.type = t.best
        elif t.best != t.type:
            self.log(now, f"{t.zone}: {t.type} ahora es {t.best}")
            t.type = t.best

    def correct(self, tid, kind):
        """Corrige a mano el tipo de una carta y devuelve su tono medido."""
        for t in self.tracks:
            if t.id == tid:
                t.votes = Counter({kind: 3})
                t.type = kind
                return t.hue
        return None

    def counts(self):
        out = {z: {"unicorns": 0, "rows": [0, 0], "types": Counter()} for z in ZONES}
        for t in self.tracks:
            if t.confirmed:
                out[t.zone]["types"][t.type] += 1
                row = self.row_of(t.x)
                if row:
                    out[t.zone]["rows"][row - 1] += 1
                out[t.zone]["unicorns"] += t.type in UNICORNS
        return out

    def _check_winner(self, now):
        c = self.counts()
        winner = next((z for z in (A, B) if c[z]["unicorns"] >= self.goal), None)
        if winner and winner != self.winner:
            self.log(now, f"{winner} llegó a {self.goal} unicornios")
        self.winner = winner

    def state(self):
        return {
            "cards": [
                {"id": t.id, "type": t.type, "zone": t.zone, "quad": t.quad, "seen": t.missing == 0}
                for t in self.tracks
                if t.confirmed
            ],
            "zones": self.counts(),
            "events": self.events[-40:],
            "winner": self.winner,
        }
