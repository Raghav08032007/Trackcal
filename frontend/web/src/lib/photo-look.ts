/* "Make my character from a photo", entirely on this device: the same pose model the camera uses finds the face and body in
 * the photo, a few patches of pixels are read (cheeks, above the forehead, chest, thighs, shoes), and the nearest swatches are
 * chosen. A full-length photo gives clothes too; a selfie gives skin and hair. The photo is never uploaded or kept: the image
 * and the model are released as soon as the colours are picked. */
import {HAIR,SKIN,contrast,nearest} from './avatar-look';

type Pt={x:number;y:number;visibility?:number};
type Rgb=[number,number,number];
type Pixels={width:number;height:number;data:ArrayLike<number>};
export type Part='skin'|'hair'|'top'|'shorts'|'shoes';
export type PhotoLook={skin:string|null;hair:string|null;top:string|null;shorts:string|null;shoes:string|null;
 /** Clothes whose closest colour unlocks at a later level, so a near one you have was used instead. */
 later:Part[]};
/** Outfit colours: all of them, and the ones this person has unlocked (the photo only picks from those). */
export type Palette={all:string[];open:string[]};

async function landmarks(bitmap:ImageBitmap,width:number,height:number):Promise<Pt[]|null>{
 const worker=new Worker('/pose-worker.js');
 try{
  return await new Promise<Pt[]|null>((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error('timeout')),60000);
   worker.onmessage=({data})=>{
    if(data.type==='ready')worker.postMessage({type:'frame',bitmap,timestamp:1,width,height},[bitmap]);
    else if(data.type==='pose'){clearTimeout(timer);resolve((data.landmarks?.[0] as Pt[]|undefined)??null);}
    else if(data.type==='error'||data.type==='skip'){clearTimeout(timer);resolve(null);}
   };
   worker.postMessage({type:'init',variant:'lite'});
  });
 }finally{worker.terminate();}
}

function pixels(img:Pixels,cx:number,cy:number,r:number):Rgb[]{
 const px:Rgb[]=[];
 for(let y=Math.round(cy-r);y<=cy+r;y++)for(let x=Math.round(cx-r);x<=cx+r;x++){if(x<0||y<0||x>=img.width||y>=img.height)continue;const i=(y*img.width+x)*4;px.push([img.data[i],img.data[i+1],img.data[i+2]]);}
 return px;
}

/** The middle colour of a small patch, so a shadow or a highlight doesn't decide it. */
function patch(img:Pixels,cx:number,cy:number,r:number):Rgb|null{
 const px=pixels(img,cx,cy,r);if(px.length<5)return null;
 px.sort((a,b)=>(a[0]+a[1]+a[2])-(b[0]+b[1]+b[2]));return px[Math.floor(px.length/2)];
}

/** The colour most of these pixels share (in coarse buckets), averaged within that bucket: a striped or printed shirt gives
 *  its main colour, not a muddy mix of the stripes. Null when there is too little to go on. */
export function dominant(px:Rgb[]):Rgb|null{
 if(px.length<12)return null;
 const buckets=new Map<number,{n:number;sum:Rgb}>();
 for(const [r,g,b] of px){const key=(r>>5)<<6|(g>>5)<<3|(b>>5),cell=buckets.get(key)??{n:0,sum:[0,0,0]};cell.n++;cell.sum[0]+=r;cell.sum[1]+=g;cell.sum[2]+=b;buckets.set(key,cell);}
 let best={n:0,sum:[0,0,0] as Rgb};for(const cell of buckets.values())if(cell.n>best.n)best=cell;
 // Then every pixel near that colour, not only those in its bucket (a dark fabric's shades straddle a bucket edge), and the
 // middle of them per channel, so a highlight or a seam doesn't pull it.
 const centre=best.sum.map(v=>v/best.n),near=px.filter(([r,g,b])=>Math.hypot(r-centre[0],g-centre[1],b-centre[2])<40);
 const mid=(i:number)=>{const v=near.map(c=>c[i]).sort((a,b)=>a-b);return v[v.length>>1];};
 return [mid(0),mid(1),mid(2)];
}

/** The nearest unlocked colour, and whether a closer one exists among those still locked. */
function cloth(rgb:Rgb|null,palette:Palette):{color:string|null;later:boolean}{
 if(!rgb)return {color:null,later:false};
 const color=nearest(rgb,palette.open.length?palette.open:palette.all);
 return {color,later:nearest(rgb,palette.all)!==color};
}

/** Reads the colours from a photo's pixels and the pose model's 33 landmarks (normalised 0-1). Each part needs its own
 *  landmarks to be clearly seen, so a selfie never guesses at shoes and a photo from behind never guesses at a face. */
export function readLook(img:Pixels,p:Pt[],palette:Palette):PhotoLook|null{
 if(p.length<11)return null;
 const {width,height}=img,at=(i:number)=>({x:p[i].x*width,y:p[i].y*height}),seen=(...ids:number[])=>ids.every(i=>p[i]&&(p[i].visibility??1)>.5);
 const look:PhotoLook={skin:null,hair:null,top:null,shorts:null,shoes:null,later:[]};
 const face=seen(0,2,5);
 let skinRgb:Rgb|null=null;
 if(face){
  const nose=at(0),eyeL=at(2),eyeR=at(5),eyes={x:(eyeL.x+eyeR.x)/2,y:(eyeL.y+eyeR.y)/2};
  const span=Math.hypot(eyeL.x-eyeR.x,eyeL.y-eyeR.y)||10,r=Math.max(2,span*.12);
  const mouth=p[9]&&p[10]?{x:(at(9).x+at(10).x)/2,y:(at(9).y+at(10).y)/2}:{x:nose.x,y:nose.y+span*.6};
  // "Down" is down the face (eyes to mouth), so a tilted or sideways photo is read the same as an upright one.
  const faceLen=Math.hypot(mouth.x-eyes.x,mouth.y-eyes.y)||span,down={x:(mouth.x-eyes.x)/faceLen,y:(mouth.y-eyes.y)/faceLen};
  // Cheeks: a little way from the nose towards each ear, just below the eyes.
  const cheeks=[7,8].filter(e=>p[e]).map(e=>{const ear=at(e),c={x:nose.x+(ear.x-nose.x)*.4+down.x*span*.1,y:nose.y+(ear.y-nose.y)*.4+down.y*span*.1};return patch(img,c.x,c.y,r);}).filter(Boolean) as Rgb[];
  // Up from the eyes by k times the eyes-to-mouth distance: the forehead around k=.45, hair from about k=.7 to 2.
  const above=(k:number,radius:number)=>patch(img,eyes.x+(eyes.x-mouth.x)*k,eyes.y+(eyes.y-mouth.y)*k,radius);
  const far=(a:Rgb,b:Rgb)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
  if(cheeks.length){
   const mean=(list:Rgb[])=>list.reduce((a,c)=>[a[0]+c[0]/list.length,a[1]+c[1]/list.length,a[2]+c[2]/list.length],[0,0,0]) as Rgb;
   // The forehead joins the cheeks when it is skin too (dark hair or a cap is much further away), so shade from glasses or a beard
   // on the cheeks weighs less.
   const forehead=above(.45,r),skins=forehead&&far(forehead,mean(cheeks))<90?[...cheeks,forehead]:cheeks;skinRgb=mean(skins);
   look.skin=nearest(skinRgb,SKIN);
   // Hair: the first few patches above the forehead that are neither skin nor background. Only the nearest ones count, because
   // further up a small head in a full-length photo soon gives way to the wall behind it. The background: what is beside the head, well clear of it on both sides.
   const clear=(k:number,side:number)=>patch(img,eyes.x-down.x*faceLen*k-down.y*faceLen*side,eyes.y-down.y*faceLen*k+down.x*faceLen*side,r*1.2);
   const beside=[clear(1,-5),clear(1,5),clear(3.6,0)].filter(Boolean) as Rgb[];
   const hair:Rgb[]=[];
   // Unlike the skin and the forehead (lit, it can be much brighter than the cheeks; one cheek alone may be a lens of sunglasses),
   // judged as the eye sees colour: fair hair is close to fair skin, but yellower.
   const skinLike=forehead&&skins.includes(forehead)?[skinRgb,forehead]:[skinRgb];
   for(let k=.7;k<=2.05&&hair.length<3;k+=.1){const c=above(k,r*1.2);if(c&&skinLike.every(s=>contrast(c,s)>12)&&beside.every(b=>contrast(c,b)>10))hair.push(c);}
   if(hair.length===3){hair.sort((a,b)=>(a[0]+a[1]+a[2])-(b[0]+b[1]+b[2]));look.hair=nearest(hair[1],HAIR);}
  }
 }
 // Arms in front of the body and bare legs below shorts are skin, not clothes: leave out pixels that look like the skin found
 // above, unless that is most of them (a top the colour of the skin).
 const clothes=(px:Rgb[])=>{if(!skinRgb)return px;const skin=skinRgb,kept=px.filter(c=>contrast(c,skin)>15);return kept.length>=px.length*.3?kept:px;};
 if(p.length>=33&&seen(11,12)){
  const sL=at(11),sR=at(12),width2=Math.hypot(sL.x-sR.x,sL.y-sR.y)||20,r=Math.max(1,width2*.03);
  // A hip the model can't see (cropped photo) is placed where it usually is: about 1.3 shoulder widths below.
  const hip=(h:number,s:{x:number;y:number})=>seen(h)?at(h):{x:s.x,y:s.y+width2*1.3};
  const hL=hip(23,sL),hR=hip(24,sR);
  // Top: a grid over the chest and upper belly (bent over, the lower belly can be trousers), away from the arms at the sides.
  const top:Rgb[]=[];
  for(let v=.15;v<=.52;v+=.074)for(let u=.28;u<=.73;u+=.112){const a={x:sL.x+(sR.x-sL.x)*u,y:sL.y+(sR.y-sL.y)*u},b={x:hL.x+(hR.x-hL.x)*u,y:hL.y+(hR.y-hL.y)*u};top.push(...pixels(img,a.x+(b.x-a.x)*v,a.y+(b.y-a.y)*v,r));}
  const t=cloth(dominant(clothes(top)),palette);look.top=t.color;if(t.later)look.later.push('top');
  // Shorts or trousers: down the middle of each thigh.
  if(seen(23,24,25,26)){
   const legs:Rgb[]=[];
   for(const [h,k] of [[23,25],[24,26]]){const a=at(h),b=at(k);for(let s=.25;s<=.7;s+=.09)legs.push(...pixels(img,a.x+(b.x-a.x)*s,a.y+(b.y-a.y)*s,r));}
   const s=cloth(dominant(clothes(legs)),palette);look.shorts=s.color;if(s.later)look.later.push('shorts');
  }
  // Shoes: along each foot, from heel to toes.
  if(seen(29,31)||seen(30,32)){
   const feet:Rgb[]=[];
   for(const [h,f] of [[29,31],[30,32]]){if(!seen(h,f))continue;const a=at(h),b=at(f);for(let s=.25;s<=.75;s+=.125)feet.push(...pixels(img,a.x+(b.x-a.x)*s,a.y+(b.y-a.y)*s,Math.max(1,r*.8)));}
   const f=cloth(dominant(feet),palette);look.shoes=f.color;if(f.later)look.later.push('shoes');
  }
 }
 return look.skin||look.top?look:null;
}

export async function lookFromPhoto(file:Blob,palette:Palette):Promise<PhotoLook|null>{
 const source=await createImageBitmap(file),scale=Math.min(1,640/Math.max(source.width,source.height));
 const width=Math.round(source.width*scale),height=Math.round(source.height*scale);
 const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});
 try{
  if(!ctx)return null;
  ctx.drawImage(source,0,0,width,height);
  const p=await landmarks(await createImageBitmap(canvas),width,height);if(!p||p.length<11)return null;
  return readLook(ctx.getImageData(0,0,width,height),p,palette);
 }finally{source.close();ctx?.clearRect(0,0,width,height);canvas.width=0;}
}
