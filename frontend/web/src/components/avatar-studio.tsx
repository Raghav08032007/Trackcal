'use client';
/* Your character: dress the 3D coach your way, or make it from a photo of yourself (read on this device, never kept): skin and
 * hair from your face, and from a photo from head to toe your top, shorts or trousers and shoes too.
 * Outfit colours and accessories unlock as you train: a new level every 4 active days. Optionally the exercise demos
 * show your character instead of the coach. */
import { t, msg, locale, loadScreenTexts, subscribe, textsVersion } from "@/lib/i18n";
import { localeOf } from "@/lib/i18n/locales";
import {lazy,Suspense,useCallback,useEffect,useRef,useState,useSyncExternalStore} from 'react';
import {Lock,Sparkles,Camera,RotateCcw} from 'lucide-react';
import {ACCESSORIES,DEFAULT_LOOK,HAIR,OUTFIT,SKIN,avatarLevel,clearLook,saveLook,saveSnapshot,unlocked,useAvatarLook,useProfileCoach,type AvatarLook} from '@/lib/avatar-look';
import {MOVES} from '@/lib/pose/exercise-motions';
import {useActiveDays} from '@/lib/workouts';

// This screen's newer texts in each language (lib/i18n/screens/character, built by scripts/i18n/screens/character.py).
const TEXTS=import.meta.glob<{default:Record<string,string>}>("../lib/i18n/screens/character/*.json");
const PART_LABEL={skin:msg("Skin"),hair:msg("Hair"),top:msg("Top"),shorts:msg("Shorts"),shoes:msg("Shoes")} as const;

const Avatar3D=lazy(()=>import('./avatar-3d').then(module=>({default:module.Avatar3D})));
const PREVIEW=[['squat',"Squat"],['jack',"Jumping jack"],['curl',"Curl"]] as const;
/** Three short steps instead of one long screen of 64 controls (ease-of-use audit, Phase 4b). */
const STEPS=[['you',msg("1 · You")],['clothes',msg("2 · Clothes")],['extras',msg("3 · Extras")]] as const;
type Step=(typeof STEPS)[number][0];

function Swatches({label,colors,value,level,onPick}:{label:string;colors:{color:string;level:number;name?:string}[];value:string;level:number;onPick:(c:string)=>void}){
 return <fieldset className="studio-swatches"><legend>{label}</legend><div role="radiogroup" aria-label={label}>
  {colors.map(({color,level:need,name})=>{const open=unlocked(level,need);
   return <button key={color} type="button" role="radio" aria-checked={value===color} disabled={!open} title={open?(name?t(name):color):t("Unlocks at level {n}",{n:need})}
    aria-label={open?(name?t(name):color):t("Locked: unlocks at level {n}",{n:need})} style={{'--swatch':color} as React.CSSProperties} onClick={()=>onPick(color)}>{!open&&<Lock size={12} aria-hidden="true"/>}</button>;})}
 </div></fieldset>;
}

export function AvatarStudio(){
 useSyncExternalStore(subscribe,textsVersion,textsVersion);const code=locale();
 useEffect(()=>{loadScreenTexts(TEXTS,code).catch(()=>{/* offline: English until the file arrives */});},[code]);
 const saved=useAvatarLook(),profileModel=useProfileCoach(),look=saved??{...DEFAULT_LOOK,model:profileModel},days=useActiveDays(),{level,next}=avatarLevel(days.length);
 const [step,setStep]=useState<Step>('you'),[move,setMove]=useState<(typeof PREVIEW)[number][0]>('squat'),[failed,setFailed]=useState(false),[status,setStatus]=useState(''),[busy,setBusy]=useState(false);
 const file=useRef<HTMLInputElement>(null);
 const failed3d=useCallback(()=>setFailed(true),[]);   // stable, so a colour change never rebuilds the 3D scene
 const set=(patch:Partial<AvatarLook>)=>saveLook({...look,...patch});
 const plain=(list:string[])=>list.map(color=>({color,level:1}));
 const nextUnlock=[...OUTFIT.map(o=>({level:o.level,name:o.name})),...ACCESSORIES.map(a=>({level:a.level,name:a.name}))].filter(u=>u.level===level+1);

 async function fromPhoto(blob:File){
  setBusy(true);setStatus(t("Looking at your photo on this device…"));
  try{const {lookFromPhoto}=await import('@/lib/photo-look');
   const found=await lookFromPhoto(blob,{all:OUTFIT.map(o=>o.color),open:OUTFIT.filter(o=>unlocked(level,o.level)).map(o=>o.color)});
   if(!found)setStatus(t("I couldn't find you clearly. Try a well-lit photo facing the camera, or pick the colours yourself."));
   else{
    const parts=(['skin','hair','top','shorts','shoes'] as const).filter(part=>found[part]);
    set(Object.fromEntries(parts.map(part=>[part,found[part]])) as Partial<AvatarLook>);
    const list=new Intl.ListFormat(localeOf(code).format,{type:'conjunction'}).format(parts.map(part=>t(PART_LABEL[part])));
    setStatus(t("Picked from your photo: {parts}. The photo was not kept.",{parts:list})+(found.later.length?' '+t("Some clothes use the nearest colour you have unlocked; closer ones unlock as you train."):''));}}
  catch(error){console.warn("photo look:",error instanceof Error?error.message:error);setStatus(t("That photo couldn't be read. Try a JPG or PNG, or pick the colours yourself."));}
  finally{setBusy(false);if(file.current)file.current.value='';}
 }

 return <main className="wellness-page avatar-studio">
  <section className="studio-head"><span className="eyebrow">{t("YOUR CHARACTER")}</span><h1>{t("Make the coach look like you.")}</h1>
   <p>{t("Pick your skin, hair and kit. New colours and accessories unlock as you train. Saved on this device only.")}</p></section>
  <div className="studio-layout">
   <div className="studio-stage">
    <div className="studio-level" aria-label={t("Level {n}",{n:level})}><Sparkles size={18} aria-hidden="true"/><strong>{t("Level {n}",{n:level})}</strong>
     <progress max={4} value={next===null?4:days.length%4}/>
     <small>{next===null?t("Top level: everything is unlocked."):t("{n} more active days to level {level}.",{n:next-days.length,level:level+1})}{nextUnlock.length>0&&next!==null?' '+t("Unlocks: {list}.",{list:nextUnlock.map(u=>t(u.name)).join(', ')}):''}</small></div>
    <div className="studio-preview">
     {failed?<p className="studio-fallback">{t("3D preview isn't available on this device. Your choices are still saved.")}</p>
      :<Suspense fallback={<div className="studio-loading">{t("Loading your character…")}</div>}><Avatar3D key={look.model} move={MOVES[move]} gear={move==='curl'?'dumbbell':'body'} title={t("Your character")} playing onFail={failed3d} model={look.model} showAngle={false} look={look} snapshotKey={saved?JSON.stringify(saved)+move:undefined} onSnapshot={saveSnapshot}/></Suspense>}
    </div>
    <div className="studio-moves" role="group" aria-label={t("Preview move")}>{PREVIEW.map(([id,label])=><button key={id} type="button" aria-pressed={move===id} onClick={()=>setMove(id)}>{t(label)}</button>)}</div>
   </div>
   <div className="studio-controls account-card">
    <div className="studio-steps" role="tablist" aria-label={t("Character steps")}>{STEPS.map(([id,label])=>
     <button key={id} type="button" role="tab" id={`studio-tab-${id}`} aria-selected={step===id} aria-controls={`studio-panel-${id}`} onClick={()=>setStep(id)}>{t(label)}</button>)}</div>
    {step==='you'&&<div role="tabpanel" id="studio-panel-you" aria-labelledby="studio-tab-you" className="studio-panel">
     <div className="studio-photo">
      <button type="button" className="account-primary" disabled={busy} onClick={()=>file.current?.click()}><Camera size={18} aria-hidden="true"/> {t("Start from a photo of me")}</button>
      <input ref={file} type="file" accept="image/*" capture="user" hidden onChange={e=>{const f=e.target.files?.[0];if(f)void fromPhoto(f);}}/>
      <small>{t("Read on this device, then discarded: never uploaded or saved. A photo from head to toe gives your clothes too.")}</small>
      {status&&<p role="status">{status}</p>}
     </div>
     <fieldset className="studio-body"><legend>{t("Body")}</legend><div role="radiogroup" aria-label={t("Body")}>
      {([['f',msg("Woman")],['m',msg("Man")]] as const).map(([id,label])=><button key={id} type="button" role="radio" aria-checked={look.model===id} onClick={()=>set({model:id})}>{t(label)}</button>)}</div></fieldset>
     <Swatches label={t("Skin")} colors={plain(SKIN)} value={look.skin} level={level} onPick={skin=>set({skin})}/>
     <Swatches label={t("Hair")} colors={plain(HAIR)} value={look.hair} level={level} onPick={hair=>set({hair})}/>
    </div>}
    {step==='clothes'&&<div role="tabpanel" id="studio-panel-clothes" aria-labelledby="studio-tab-clothes" className="studio-panel">
     <Swatches label={t("Top")} colors={OUTFIT} value={look.top} level={level} onPick={top=>set({top})}/>
     <Swatches label={t("Shorts")} colors={OUTFIT} value={look.shorts} level={level} onPick={shorts=>set({shorts})}/>
     <Swatches label={t("Shoes")} colors={OUTFIT} value={look.shoes} level={level} onPick={shoes=>set({shoes})}/>
    </div>}
    {step==='extras'&&<div role="tabpanel" id="studio-panel-extras" aria-labelledby="studio-tab-extras" className="studio-panel">
     <fieldset className="studio-accessories"><legend>{t("Accessory")}</legend><div role="radiogroup" aria-label={t("Accessory")}>
      {ACCESSORIES.map(a=>{const open=unlocked(level,a.level);return <button key={a.id} type="button" role="radio" aria-checked={look.accessory===a.id} disabled={!open} onClick={()=>set({accessory:a.id})}>{!open&&<Lock size={12} aria-hidden="true"/>} {t(a.name)}{!open&&<small> · {t("level {n}",{n:a.level})}</small>}</button>;})}</div></fieldset>
     <label className="pref-switch studio-demos"><input type="checkbox" role="switch" checked={look.onDemos} onChange={e=>set({onDemos:e.target.checked})}/>{t("Show my character in the exercise demos")}</label>
     {saved&&<button type="button" className="studio-reset" onClick={()=>{clearLook();setStatus(t("Back to the coach's own look."));}}><RotateCcw size={16} aria-hidden="true"/> {t("Back to the coach's look")}</button>}
    </div>}
    {step!=='extras'&&<button type="button" className="account-secondary studio-next" onClick={()=>setStep(step==='you'?'clothes':'extras')}>{t("Next")}</button>}
   </div>
  </div>
 </main>;
}
