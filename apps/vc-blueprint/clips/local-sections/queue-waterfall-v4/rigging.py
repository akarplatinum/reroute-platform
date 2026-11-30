"""Two-link arm constraints for the current 2D human rig; no framework migration."""
import math

def elbow(shoulder,wrist,upper=38,lower=40,bend=1):
 sx,sy=shoulder;wx,wy=wrist;dx,dy=wx-sx,wy-sy;distance=math.hypot(dx,dy)
 distance=max(abs(upper-lower)+.01,min(upper+lower-.01,distance))
 theta=math.atan2(dy,dx);alpha=math.acos(max(-1,min(1,(upper*upper+distance*distance-lower*lower)/(2*upper*distance))))
 ex=sx+upper*math.cos(theta+bend*alpha);ey=sy+upper*math.sin(theta+bend*alpha)
 # Clamp the target to the reachable circle to keep both limb lengths fixed.
 a=math.atan2(dy,dx);return (ex,ey),(sx+distance*math.cos(a),sy+distance*math.sin(a))

def install(opening):
 original=opening.human_art
 def human_art(kind,pose,phase,look,blink):
  skin=['#d6a187','#b77d64','#e0b598'][kind%3];shirt=['#a66c62','#6f9a8b','#c1a367'][kind%3]
  q=phase/11 if pose in ['reach','scan'] else phase/12*math.tau
  targets=[(-39,-78),(34,-80)]
  if pose=='walk':targets=[(-34+math.sin(q)*13,-80),(34-math.sin(q)*13,-80)]
  if pose=='think':targets=[(-24,-94),(28,-169)]
  if pose in ['reach','scan']:
   targets=[(-32,-96-8*q),(45+34*q,-73-44*q)]
  # Draw the left upper arm in its own shoulder frame. Only the far forearm was fixed before.
  art=original(kind,pose,phase,look,blink)
  left_start=art.index('<path d="M-24 -135 Q-46 -103 -34 -80"')
  right_end=art.index('<g transform="rotate(',left_start)
  limbs=''
  for side,(shoulder,target,bend) in enumerate([((-24,-135),targets[0],1),((20,-135),targets[1],-1)]):
   joint,end=elbow(shoulder,target,bend=bend)
   limbs+=opening.p(f'M{shoulder[0]} {shoulder[1]} L{joint[0]} {joint[1]} L{end[0]} {end[1]}',stroke=skin,sw=10)
   limbs+=opening.el(end[0],end[1],6,6,skin)
   dx,dy=joint[0]-shoulder[0],joint[1]-shoulder[1]
   limbs+=opening.p(f'M{shoulder[0]} {shoulder[1]} l{dx*.42} {dy*.42}',stroke=shirt,sw=15)
  return art[:left_start]+limbs+art[right_end:]
 opening.human_art=human_art;opening.person.cache_clear()
