/* Developer tool: the 3D coach doing one exercise full screen, for recording example videos (tools/video-bench/make-videos.mjs).
 * ?kind=squat&reps=8&turn=0&speed=1&model=f  turn: extra camera angle in degrees. Sets window.stage = {started, done}.
 * &lead=1000&tail=1000: stand still in the start pose that long before the first rep and after the last, as people do.
 * &walk=out: walks out of the frame to the side for 1.5 s mid-set and back (slid half way and clipped: a canvas moved wholly off-screen
 *  stopped the page drawing, and the recording froze on an empty frame); &walk=near: comes 20% closer and back during the set; &walk=far: steps back to 65% size and returns.
 * ?asana=vrikshasana&secs=6  instead holds one yoga asana's demo pose for that long (tools/video-bench/yoga.mjs). */
import {createRoot} from 'react-dom/client';
import {useEffect,useState} from 'react';
import {Avatar3D} from '@/components/avatar-3d';
import {MOVES} from '@/lib/pose/exercise-motions';
import {EXERCISES,gearOf,type ExerciseKind} from '@/lib/pose/types';
import {EXERCISE_CONFIG} from '@/lib/pose/exercise-config';
import {DEFAULT_LOOK,type AvatarLook} from '@/lib/avatar-look';
import {ASANA_BY_ID,moveOf} from '@/lib/yoga/asanas';

const q=new URLSearchParams(location.search),kind=(q.get('kind')??'squat') as ExerciseKind,reps=Number(q.get('reps')??8),speed=Number(q.get('speed')??1);
const look:AvatarLook|null=q.get('look')?{...DEFAULT_LOOK,...JSON.parse(q.get('look')!)}:null;
const turn=Number(q.get('turn')??0)*Math.PI/180,model=(q.get('model')??'f') as 'f'|'m';
const lead=Number(q.get('lead')??0),tail=Number(q.get('tail')??300),walk=q.get('walk');
const asana=ASANA_BY_ID[q.get('asana')??''],secs=Number(q.get('secs')??6);
const stage={started:0,done:false,repMs:asana?secs*1000/Math.max(1,reps):1300*MOVES[kind].keys.length/speed,oneAngle:asana?false:!EXERCISE_CONFIG[kind].bothAngles,plane:asana?asana.view:EXERCISE_CONFIG[kind].plane};(window as unknown as {stage:typeof stage}).stage=stage;

/** A thin bar along the top that changes every frame: the screen recorder only writes frames when the page changes, so without it the
 *  seconds when the coach is out of the picture would vanish from the video and squeeze its timeline. */
function Ticker(){const [w,setW]=useState(0);useEffect(()=>{let f=0;const tick=()=>{setW(x=>(x+1)%640);f=requestAnimationFrame(tick);};f=requestAnimationFrame(tick);return ()=>cancelAnimationFrame(f);},[]);
 return <div style={{position:'absolute',top:0,left:0,height:3,width:w,background:'#94a3b8',zIndex:2}}/>;}

/** One function for the life of the page: a new one each render would rebuild the 3D scene (it is an effect dependency). */
const failed=()=>{document.title='avatar failed';};

function Stage(){
 const [on,setOn]=useState(true),[moving,setMoving]=useState(lead<=0),[shift,setShift]=useState('none'),[clip,setClip]=useState('none');
 useEffect(()=>{let ready0=0;const id=setInterval(()=>{const ready=document.querySelector('.avatar-3d[data-ready]');const now=performance.now();
  if(ready&&!ready0)ready0=now;
  if(ready0&&!stage.started&&now-ready0>=lead){stage.started=now;setMoving(true);}      // the reps start after the lead-in
  if(stage.started&&walk){const f=Math.min(1,(now-stage.started)/(reps*stage.repMs));   // share of the set done
   if(walk==='out'){const k=f<.35||f>.6?0:f<.42?(f-.35)/.07:f<.53?1:(.6-f)/.07;setShift(`translateX(${-50*k}%)`);setClip(k>0?`inset(0 ${100*k}% 0 0)`:'none');}
   else if(walk==='near')setShift(`scale(${1+.2*Math.sin(Math.PI*f)})`);else if(walk==='far')setShift(`scale(${1-.35*Math.sin(Math.PI*f)})`);}
  if(stage.started&&now-stage.started>=reps*stage.repMs)setMoving(false);               // back in the start pose, holding still
  if(stage.started&&now-stage.started>=reps*stage.repMs+tail){setOn(false);stage.done=true;clearInterval(id);}},50);return ()=>clearInterval(id);},[]);
 return <div style={{position:'fixed',inset:0,background:'#e9eef2'}}><Ticker/>{on&&<div style={{width:'100%',height:'100%',transform:shift,clipPath:clip,transformOrigin:'50% 60%'}}><Avatar3D move={asana?moveOf(asana):MOVES[kind]} gear={asana?'body':gearOf(kind)} title={asana?asana.english:EXERCISES[kind].title} playing onFail={failed} speed={moving?speed:0} model={model} showAngle={false} turn={turn} sway={false} look={look}/></div>}</div>;
}
createRoot(document.getElementById('root')!).render(<Stage/>);
