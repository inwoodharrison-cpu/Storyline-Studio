"""Bounded local visual contract tests, no narration/network/full video."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
KIT=ROOT/"video-maker"

class WorldVisualContract(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"),"Node not installed")
    def test_engine_modules_parse(self):
        for name in ("existing.js","outfits.js","director.js","world.js"):
            result=subprocess.run(["node","--check",str(KIT/"engine"/name)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
    @unittest.skipUnless(os.environ.get("STORYLINE_WORLD_VISUAL")=="1","opt-in actual local Chromium")
    def test_exact_cast_wardrobes_skin_motion_and_real_hq(self):
        script=r"""
import {chromium} from 'playwright';
import {resolve} from 'node:path';
import {existsSync} from 'node:fs';
const b=await chromium.launch({...(process.env.STORYLINE_CHROMIUM?{executablePath:process.env.STORYLINE_CHROMIUM}:{}),args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
try {
 const p=await b.newPage();let hq=0;
 const html=\`<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script><script type="module">
 import * as T from 'three';import {loadExisting,existingChar} from '/engine/existing.js';import {prepareSharedPlaces,buildPlace} from '/engine/world.js';
 const ids=['big-ears','ginger-man','wide-head','pineapple-man','tiny-grandad'];
 const oldPalette=(c)=>{let a=[];c.root.traverse(o=>{if(o.isMesh&&o.material){a.push(o.material.name+':'+(o.material.color?.getHexString()||'')+':'+(o.material.map?.uuid||''));}});return a};
 try{
 await loadExisting();const results=[];
 for(const id of ids){
 const original=existingChar({existing:id}),before=oldPalette(original),alternate=existingChar({existing:id,outfit:1}),after=oldPalette(original);
 results.push({id,changes:alternate.outfitChanges,defaultChanges:original.outfitChanges,unchanged:JSON.stringify(before)===JSON.stringify(after)});
 }
 const c=existingChar({existing:'tiny-grandad'});let skin;c.root.traverse(o=>{if(o.isSkinnedMesh)skin=o;});
 if(!skin)throw Error('Missing exact skinned model');
 c.root.updateMatrixWorld(true);skin.skeleton.update();
 const h0=c.P.armL.userData.hand.getWorldPosition(new T.Vector3()),bone=skin.skeleton.bones.find(x=>x.name==='RightUpLeg'),q0=bone.quaternion.clone();
 const pose={armL:[32,10],armR:[40,10],legL:[18],legR:[-18],head:[5,8,2],torso:[4,0,2],lift:0};
 c.pose(pose);c.root.updateMatrixWorld(true);skin.skeleton.update();
 const handMovement=h0.distanceTo(c.P.armL.userData.hand.getWorldPosition(new T.Vector3()));
 const legAngle=q0.angleTo(bone.quaternion);
 await prepareSharedPlaces({shop:{kind:'shop'}});window.beforeHQ=true;
 await prepareSharedPlaces({hq:{kind:'studio_hq'}});
 const place=buildPlace({kind:'studio_hq'});let sharedMeshCount=0;
 place.group.getObjectByName('shared-walk-hq-factory-world')?.traverse(o=>{if(o.isMesh)sharedMeshCount++});
 window.evidence={results,vertices:skin.geometry.attributes.position.count,handMovement,legAngle,sharedMeshCount,asset:place.group.userData.sharedAsset};
 }catch(e){window.failure=String(e.stack||e)}
 </script>\`;
 await p.route('http://visual.test/**',r=>{
  const n=new URL(r.request().url()).pathname;
  if(n==='/')return r.fulfill({contentType:'text/html',body:html});
  let f;if(n==='/assets/world/factory-world.glb'){hq++;f=resolve('../game-ui/src/factory-world.glb');}
  else if(n.startsWith('/assets/cast/'))f=resolve('../game-ui/src/cast-glb',n.slice(13));
  else f=resolve('.'+n);
  return existsSync(f)?r.fulfill({path:f,contentType:n.endsWith('.glb')?'model/gltf-binary':'application/javascript'}):r.fulfill({status:404});
 });
 await p.goto('http://visual.test/');await p.waitForFunction(()=>window.evidence||window.failure,null,{timeout:90000});
 const result=await p.evaluate(()=>({evidence:window.evidence,failure:window.failure}));if(result.failure)throw Error(result.failure);
 console.log(JSON.stringify({...result.evidence,hqRequests:hq}));
}finally{await b.close()}
"""
        # Keep JS template syntax literal in Python (raw string).
        script=script.replace("\\`","`")
        result=subprocess.run(["node","--input-type=module","-e",script],cwd=KIT,capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stderr)
        evidence=json.loads(result.stdout.splitlines()[-1])
        self.assertEqual(len(evidence["results"]),5)
        for row in evidence["results"]:
            self.assertTrue(row["unchanged"]);self.assertEqual(row["defaultChanges"],0);self.assertGreater(row["changes"],0)
        self.assertGreater(evidence["vertices"],60000)
        self.assertGreater(evidence["handMovement"],.01)
        self.assertGreater(evidence["legAngle"],.05)
        self.assertGreater(evidence["sharedMeshCount"],10)
        self.assertEqual(evidence["asset"],"factory-world.glb")
        self.assertEqual(evidence["hqRequests"],1)

if __name__=="__main__":unittest.main()
