// A phone tab is closed when it holds too much. Every model brings its own pictures, decoded at full size, and together
// the town held over 800 MB of them. Phones never draw them above 512, so each is shrunk the moment it arrives and the big one thrown away.
import {ImageBitmapLoader} from 'three';
const LIMIT=512;
if(matchMedia('(pointer:coarse)').matches){
  const load=ImageBitmapLoader.prototype.load;
  ImageBitmapLoader.prototype.load=function(url,done,progress,fail){
    return load.call(this,url,big=>{
      const k=LIMIT/Math.max(big.width,big.height);if(k>=1)return done?.(big);
      createImageBitmap(big,{resizeWidth:Math.max(1,Math.round(big.width*k)),resizeHeight:Math.max(1,Math.round(big.height*k)),resizeQuality:'medium',premultiplyAlpha:'none',colorSpaceConversion:'none'})
        .then(small=>{if(small.width>=big.width)return done?.(big);big.close();done?.(small)},()=>done?.(big));
    },progress,fail);
  };
}
