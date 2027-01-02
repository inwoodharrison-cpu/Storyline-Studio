// Packs the studio's cast (models, cloth, faces) into one file the video maker can load: node tools/build_video_cast.mjs
import {build} from '../game-ui/node_modules/vite/dist/node/index.js';
import {fileURLToPath} from 'node:url';
const ui=fileURLToPath(new URL('../game-ui/',import.meta.url));
// The Director only needs three surface maps from the game's texture store, not the whole store.
const stub={name:'video-assets',enforce:'pre',resolveId(id){return id.endsWith('walkAssets.js')?'\0tex':null},
  load(id){if(id!=='\0tex')return null;return `import * as THREE from 'three';
import k from '${ui}src/tex/knit-n.webp';import m from '${ui}src/tex/metal-n.webp';import p from '${ui}src/tex/paint-n.webp';
const T={'knit-n':k,'metal-n':m,'paint-n':p},L=new THREE.TextureLoader();export const texture=n=>L.load(T[n]);`}};
await build({root:ui,configFile:false,logLevel:'warn',plugins:[stub],build:{outDir:'../video-maker/assets',emptyOutDir:false,assetsInlineLimit:1e9,minify:true,
  lib:{entry:'src/video/castEntry.js',formats:['es'],fileName:()=>'cast.bundle.js'},rollupOptions:{external:[/^three(\/|$)/]}}});
