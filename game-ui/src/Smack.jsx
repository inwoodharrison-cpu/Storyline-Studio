// Smack Ops 2 on its own: the game and nothing of the studio around it.
import React from 'react';
import Walk from './Walk.jsx';
import SNAPSHOT from './snapshot.json';
import {STATIONS} from './stations.js';
import './factory.css';
import './hud.css';
const none=()=>{};
export default function Smack(){
  return <div className="factory3d full walking"><Walk data={SNAPSHOT} stations={STATIONS} words={()=>['','']} next={null} blocked={false} onLeave={none} onStation={none} onEpisode={none} onNext={none}/></div>;
}
