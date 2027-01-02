// How you move, modelled on Call of Duty: sprint and tactical sprint, slide, slide cancel, dive, crouch, prone,
// bunny hop and mantle. No drawing here, only the rules, so they can be tested on their own.
const{max,min,hypot}=Math;

// Open ground runs at Call of Duty speeds. Platform levels keep the faster pace their jumps were built around.
export const OPEN={walk:4.8,sprint:6.9,tac:8.6,jump:6.6,gravity:[20,26,32]};   // gravity: held, falling, let go early
export const LEVELS={walk:4.6,sprint:8.6,tac:10.6,jump:7.4,gravity:[18,25,34]};
export const SLIDE=.72,TAC=2.4;
export const EYE={stand:.88,crouch:.6,slide:.46,dive:.42,prone:.26};
export const BODY={stand:.9,crouch:.62,slide:.5,dive:.45,prone:.34};

export function createMoves(){
  const m={stance:'stand',slide:0,dive:0,flop:0,cool:0,tac:false,tacLeft:TAC,held:0,down:false,fresh:0,want:0,tapAt:-9,clock:0,boost:0,landed:9,hops:0,mantle:null,eye:EYE.stand,body:BODY.stand};
  const slide=(speed,yaw,P)=>{m.stance='slide';m.slide=SLIDE;m.from=max(speed,P.sprint)*1.28;m.yaw=yaw;m.cool=.3;m.fresh=.001};
  const api={
    m,
    // Double tap sprint for the tactical sprint.
    tapSprint(){if(m.clock-m.tapAt<.34){m.tac=m.tacLeft>.3;m.tapAt=-9;return m.tac}m.tapAt=m.clock;return false},
    // The crouch button going down. `s`: {grounded, speed, yaw, sprinting, P}
    press(s){
      m.down=true;m.held=0;
      if(m.stance==='slide'){api.cancel();return'cancel'}
      if(m.stance==='prone'){m.stance='crouch';return'crouch'}
      if(m.stance==='dive')return null;
      if(!s.grounded){m.want=.25;return null}
      if(s.sprinting&&s.speed>s.P.walk*1.1&&m.cool<=0){slide(s.speed,s.yaw,s.P);return'slide'}
      m.stance=m.stance==='crouch'?'stand':'crouch';return m.stance
    },
    release(){m.down=false;m.fresh=0},
    // Out of a slide early, with the tactical sprint given back.
    cancel(){if(m.stance!=='slide')return false;m.stance='stand';m.slide=0;m.tacLeft=m.tacMax||TAC;m.boost=max(m.boost,1.6);m.cool=.18;return true},
    // The jump button. Returns what the jump should do: 'up' to leave the ground, 'stand' if it only got you up.
    jump(s){
      if(m.stance==='prone'){m.stance='crouch';return'stand'}
      if(m.stance==='crouch'){m.stance='stand';return'stand'}
      if(m.stance==='dive')return'none';
      if(m.stance==='slide'){api.cancel();m.boost=max(m.boost,2.2);return'up'}
      // A hop timed as you land keeps the speed you had, and adds a little.
      if(m.landed<.17&&s.speed>s.P.walk*1.2){m.hops++;m.boost=min(3.2,m.boost+.55)}else m.hops=0;
      return'up'
    },
    land(){m.landed=0;if(m.stance==='dive'){m.stance='prone';m.flop=.4;return'flop'}return null},
    stand(){m.stance='stand';m.slide=m.dive=m.flop=0;m.mantle=null;m.tac=false;m.boost=0},
    // Once a frame. `s`: {dt, grounded, speed, yaw, sprint (held), forward (-1..1), side (-1..1), mag, roomToStand, P}
    // Returns {top, events}: the speed to aim for and what just happened.
    step(s){
      const{dt,P}=s,events=[];m.clock+=dt;m.cool=max(0,m.cool-dt);m.flop=max(0,m.flop-dt);m.want=max(0,m.want-dt);m.landed+=s.grounded?dt:0;
      if(m.down)m.held+=dt;
      // Sprinting only goes forwards, and stands you up.
      const sprinting=s.sprint&&s.forward>.5&&s.mag>.3&&m.stance!=='slide'&&m.stance!=='dive'&&!m.flop;
      if(sprinting&&(m.stance==='crouch'||m.stance==='prone')&&!m.down&&s.roomToStand)m.stance='stand';
      if(!sprinting&&m.stance!=='slide')m.tac=false;
      // Keeping crouch held out of a sprint turns the slide into a dive; held while still, it drops you prone.
      if(m.down&&m.stance==='slide'&&m.fresh&&m.held>.22&&s.grounded){m.stance='dive';m.slide=0;m.dive=.9;m.fresh=0;events.push('dive')}
      if(m.down&&m.stance==='crouch'&&m.held>.45&&s.speed<1){m.stance='prone';m.held=-9;events.push('prone')}
      // Crouch pressed in the air slides the moment you touch down.
      if(m.want&&s.grounded&&m.stance==='stand'&&s.speed>P.walk*1.1&&m.cool<=0){m.want=0;slide(s.speed,s.yaw,P);m.fresh=0;events.push('slide')}
      if(m.stance==='slide'){m.slide-=dt;if(m.slide<=0){m.stance=m.down||!s.roomToStand?'crouch':'stand';m.slide=0;m.cool=.22}}
      if(m.stance==='dive'){m.dive-=dt;if(s.grounded&&m.dive<.55){m.stance='prone';m.flop=.4;events.push('flop')}}
      if(m.tac){m.tacLeft=max(0,m.tacLeft-dt);if(!m.tacLeft)m.tac=false}else if(!sprinting)m.tacLeft=min(m.tacMax||TAC,m.tacLeft+dt*.8);
      // Borrowed speed grinds away on the floor, barely at all in the air, and not in the instant you land.
      m.boost=max(0,m.boost-dt*(s.grounded?(m.landed<.16?0:m.stance==='slide'?2:7):.35));
      // Backwards and sideways are slower than forwards.
      const way=s.forward<-.2?.72:hypot(s.side,0)>.6&&s.forward<.5?.82:1;
      let top;
      if(m.stance==='slide'){const k=1-m.slide/SLIDE;top=m.from-(m.from-P.walk*1.15)*k*k}
      else if(m.stance==='dive')top=P.sprint*1.12;
      else if(m.stance==='prone')top=m.flop?0:P.walk*.24;
      else if(m.stance==='crouch')top=P.walk*.56*way;
      else top=(sprinting?(m.tac?P.tac:P.sprint):P.walk*way)+m.boost;
      m.sprinting=sprinting;
      const k=1-Math.exp(-dt*(m.stance==='dive'||m.stance==='slide'?16:11));
      m.eye+=(EYE[m.stance]-m.eye)*k;m.body+=(BODY[m.stance]-m.body)*k;
      return{top,events,sprinting}
    }};
  return api
}

// A ledge in front of you that can be climbed: higher than a step, no higher than a reach.
export function ledge(under,blocked,x,y,z,dx,dz,tall,radius){
  const len=hypot(dx,dz);if(len<.5)return null;const ux=dx/len,uz=dz/len;
  for(const reach of[radius+.35,radius+.65]){
    const tx=x+ux*reach,tz=z+uz*reach,top=under(tx,y+1.9,tz).top,up=top-y;
    if(up>.45&&up<1.9&&!blocked(tx,tz,radius*.7,top+.02,tall*.6))return{x:tx,y:top,z:tz}
  }
  return null
}
