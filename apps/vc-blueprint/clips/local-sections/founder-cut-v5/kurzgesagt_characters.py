"""Flat geometric cast for the supplied ReRoute design brief.

Coordinates use the legacy foot anchor (0, 0), nominal height 225.
No external assets, gradients, provider calls or old character geometry.
"""
from dataclasses import dataclass
from functools import lru_cache
import io
import math
import cairosvg
from PIL import Image

KURZGESAGT_PALETTE = {
    'burnt_orange': '#d97e3a', 'sage_green': '#7a9b7f',
    'dusty_purple': '#6b5b7f', 'warm_taupe': '#a89a7f',
    'coral_red': '#d97a5a', 'mustard_yellow': '#c9a83a',
    'navy_dark': '#2a3a4a', 'navy_mid': '#1a2842',
}
OUTLINE = '#1a1a1a'
ROLES = {
    'founder': ('burnt_orange', 'warm_taupe'),
    'corporate': ('dusty_purple', 'warm_taupe'),
    'helper': ('sage_green', 'mustard_yellow'),
    'student': ('coral_red', 'warm_taupe'),
    'worker': ('mustard_yellow', 'sage_green'),
    'grandmother': ('dusty_purple', 'sage_green'),
    'cofounder': ('sage_green', 'warm_taupe'),
}
SELLER_ROLES = ('helper', 'student', 'helper', 'corporate', 'worker')

@dataclass(frozen=True)
class Character:
    role: str = 'student'
    height: float = 225

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f'Unknown character role: {self.role}')
        if not math.isfinite(self.height) or self.height <= 0:
            raise ValueError('height must be positive and finite')

    @property
    def body_diameter(self):
        return self.height * .66

    @property
    def head_diameter(self):
        return self.body_diameter / 3

    def svg(self, x=0, y=0, scale=1, face=1, look=0, gesture=0, glare=0, step=0, pixel_scale=1):
        """Circles and closed semicircles; limbs rotate around body contacts.

        Non-scaling strokes preserve a 2.5px outline at each SVG display scale.
        Gaze is in screen coordinates, including mirrored characters.
        """
        body, head = (KURZGESAGT_PALETTE[c] for c in ROLES[self.role])
        outline_width = 2.5 / max(.001, abs(scale*self.height/225)*pixel_scale)
        stroke = f'stroke="{OUTLINE}" stroke-width="{outline_width}" vector-effect="non-scaling-stroke"'
        def circle(cx, cy, radius, fill, part):
            return f'<circle data-part="{part}" cx="{cx}" cy="{cy}" r="{radius}" fill="{fill}" {stroke}/>'
        def semi(cx, cy, radius, rotation, fill):
            return (f'<path data-part="limb" transform="translate({cx} {cy}) rotate({rotation})" '
                    f'd="M0 {-radius} A{radius} {radius} 0 0 1 0 {radius} Z" fill="{fill}" {stroke}/>')
        face = 1 if face >= 0 else -1
        q = max(0, min(1, gesture))
        s = f'<g transform="translate({x} {y}) scale({scale*face*self.height/225} {scale*self.height/225})">'
        # Head top -225, body top -175.5, feet bottom 0.
        for side in (-1, 1):
            s += semi(side*31, -28, 28, 90+side*step*15, body)
        s += semi(-64, -112, 29, 180+q*55, body)
        s += circle(0, -101.25, 74.25, body, 'body')
        s += semi(64, -112, 29, -q*85, body)
        s += circle(0, -200.25, 24.75, head, 'head')
        gaze = max(-1, min(1, look))*3*face
        for ex in (-9, 9):
            # Flatten dots slightly on the inner edge to communicate opposing glare.
            eye_y = -201 + (ex/9)*face*max(0, min(1, glare))*2
            s += f'<circle data-part="eye" cx="{ex+gaze}" cy="{eye_y}" r="2.8" fill="{OUTLINE}"/>'
        return s+'</g>'


def bird_art(i, look=0, blink=False, face=1, expression=0):
    return Character(SELLER_ROLES[i % len(SELLER_ROLES)]).svg(face=face, look=look, glare=expression, pixel_scale=1.35)


def bird(i, t, x, y, scale=1, face=1, look=0, gesture=0):
    # The instructor must clear the video title bar with the new separate head.
    if i == 2 and x == 350 and y == 356:
        scale = min(scale, .80)
    return Character(SELLER_ROLES[i % len(SELLER_ROLES)]).svg(x,y,scale,face,look,gesture,pixel_scale=1.5)


def posed_bird(i,t,look,face,gesture,glare):
    return Character(SELLER_ROLES[i % len(SELLER_ROLES)]).svg(face=face,look=look,gesture=gesture,glare=glare)


@lru_cache(maxsize=64)
def sprite(role, face=1, look=0, gesture=0, step=0):
    art=Character(role).svg(face=face,look=look,gesture=gesture,step=step)
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260">'+art+'</svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=324,output_height=351))).convert('RGBA')


def install(listing, classroom, queue, opening, historical):
    """Connect imported scene modules without editing their shared source files."""
    listing.bird_art=bird_art
    listing.actor.cache_clear()
    listing.portrait.cache_clear()
    listing.story.a.rig.bird=bird
    classroom.a.rig.bird=bird
    opening.o.rig.bird=bird
    queue.posed_bird=posed_bird
    def human_art(kind,pose,phase,look,blink):
        role=('founder','corporate','worker')[kind%3]
        return Character(role).svg(look=look,gesture=phase/11 if pose in ('reach','scan','think') else 0,
                                   step=math.sin(phase/12*math.tau) if pose=='walk' else 0)
    opening.human_art=human_art
    opening.person.cache_clear()
    historical.grandma=lambda face=1: sprite('grandmother',face)
    for module in (listing,queue,opening,historical):
        module.NAVY=KURZGESAGT_PALETTE['navy_dark']
    # Replace the opening's gradient sky with the requested solid navy.
    opening.sky=lambda: Image.new('RGB',(1920,1080),KURZGESAGT_PALETTE['navy_dark'])
    classroom.a.BG=KURZGESAGT_PALETTE['navy_dark']
