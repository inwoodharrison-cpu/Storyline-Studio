// What each of the six can do on the floor. The server holds the points (studio/walk.py) and pays once a day.
export const KEYS=['director','big-ears','ginger-man','wide-head','pineapple-man','tiny-grandad'];
const PLANTS=[[-31,-21],[31,-21],[-31,21],[31,21],[-14,-11],[14,-11],[-14,6],[14,6],[4,18]];
const CRATES=[[-15,-2.5],[15,-3.5],[-26,18],[27,19],[0,19],[-14,19.5],[13,18.6]];
const SOFA=[24.2,-2.5],VENDING=[27,4.4],SCREEN=[-27,-2.5];

// kind says what counts it: desks, agents, hello, reels, call, dash, idea, or places to stand at.
export const JOBS=[
  [{id:'call',say:'Call the cast over',how:'Press Q or the megaphone',kind:'call',need:1,xp:10},
   {id:'desks',say:'Check on all eight desks',how:'Stand at each one and press E',kind:'desks',need:8,xp:40},
   {id:'idea',say:'Give Research a new idea',how:'Go to Research and type it in',kind:'idea',need:1,xp:30}],
  [{id:'agents',say:'Wave at all eight agents',how:'Get close and press F',kind:'agents',need:8,xp:30},
   {id:'hello',say:'Say hello to the other five',how:'Walk up and press E',kind:'hello',need:5,xp:25},
   {id:'screen',say:'Watch the big screen',how:'Stand in front of it',kind:'places',at:[SCREEN],reach:3.5,stay:4,need:1,xp:15}],
  [{id:'dash',say:'Sprint from one end to the other',how:'Hold Shift all the way',kind:'dash',need:1,xp:20},
   {id:'reels',say:'Find five golden reels',how:'Walk through them',kind:'reels',need:5,xp:35},
   {id:'desks',say:'Peek at three desks',how:'Stand at one and press E',kind:'desks',need:3,xp:15}],
  [{id:'crates',say:'Climb three stacks of crates',how:'Jump up with Space',kind:'places',at:CRATES,reach:1.9,above:1,need:3,xp:30},
   {id:'agents',say:'Wave at four agents',how:'Get close and press F',kind:'agents',need:4,xp:15},
   {id:'reels',say:'Find three golden reels',how:'Walk through them',kind:'reels',need:3,xp:25}],
  [{id:'tour',say:'Give the pineapple a tour',how:'Sofa, vending machine, the marked plant',kind:'places',at:[SOFA,VENDING,PLANTS[5]],reach:2.4,stay:1,need:3,xp:30},
   {id:'hello',say:'Show the pineapple to three people',how:'Walk up and press E',kind:'hello',need:3,xp:20},
   {id:'screen',say:'Let the pineapple watch the screen',how:'Stand in front of it',kind:'places',at:[SCREEN],reach:3.5,stay:4,need:1,xp:15}],
  [{id:'sit',say:'Have a rest by the sofa',how:'Stand still next to it',kind:'places',at:[SOFA],reach:1.8,stay:4,need:1,xp:15},
   {id:'plants',say:'Check on five plants',how:'Stand by each one',kind:'places',at:PLANTS,reach:2,stay:1,need:5,xp:30},
   {id:'boss',say:'Have a word with the Director',how:'Find him and press E',kind:'hello',only:0,need:1,xp:15}]
];

const today=()=>new Date().toISOString().slice(0,10);
// Half-done jobs are kept on this device for the day; finished ones come from the server.
export function progress(){
  let p;try{p=JSON.parse(localStorage.getItem('storyline-walk-jobs'))}catch{p=null}
  if(!p||p.day!==today())p={day:today(),got:{}};
  return{
    list:(who,job)=>p.got[who+job]||[],
    add(who,job,key){const l=p.got[who+job]||[];if(l.includes(key))return false;p.got[who+job]=[...l,key];try{localStorage.setItem('storyline-walk-jobs',JSON.stringify(p))}catch{}return true}
  };
}
