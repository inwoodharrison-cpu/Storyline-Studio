// Shrinks the Blender exports for the web: node pack.mjs in.glb out.glb [keep]
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';
import {dedup,prune,weld,reorder,quantize,resample,textureCompress} from '@gltf-transform/functions';import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer';import sharp from 'sharp';
const [,,from,to,keep]=process.argv;await MeshoptEncoder.ready;await MeshoptDecoder.ready;
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder});
const doc=await io.read(from);
for(const m of doc.getRoot().listMeshes())for(const p of m.listPrimitives()){const n=p.getMaterial()?.getName()||'';if(/^w_(painted|lit)$/.test(n))p.setAttribute('NORMAL',null);if(/^w_(painted|lit|gloss)$/.test(n))p.setAttribute('TEXCOORD_0',null)}
await doc.transform(dedup({keepUniqueNames:true}),weld(),resample(),...(keep?[]:[prune({keepLeaves:true}),textureCompress({encoder:sharp,targetFormat:'webp',quality:82})]),reorder({encoder:MeshoptEncoder}),...(keep?[]:[quantize({quantizePosition:14,quantizeNormal:8,quantizeTexcoord:14,quantizeColor:8})]));
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.FILTER});
if(keep)doc.getRoot().listExtensionsUsed().find(e=>e.extensionName==='EXT_meshopt_compression').setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});
await io.write(to,doc);
