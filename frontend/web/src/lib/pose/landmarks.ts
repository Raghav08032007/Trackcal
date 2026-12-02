import type {Landmark,PoseFrame} from './types';
export function normalize(frame:PoseFrame):Landmark[]|null{
 if(frame.landmarks.length!==1||frame.width<=0||frame.height<=0||!Number.isFinite(frame.timestamp))return null;
 const p=frame.landmarks[0];if(p.length!==33||p.some(l=>![l.x,l.y,l.z??0,l.visibility??0,l.presence??1].every(Number.isFinite)))return null;
 return p.map(l=>({...l,x:l.x*frame.width/frame.height}));
}
/** Keep the person exercising when anything else detected (a photo, a TV, someone far behind) is much smaller. */
export function focusPerson(frame:PoseFrame):PoseFrame{
 if(frame.landmarks.length<2)return frame;
 const area=(p:Landmark[])=>(Math.max(...p.map(l=>l.x))-Math.min(...p.map(l=>l.x)))*(Math.max(...p.map(l=>l.y))-Math.min(...p.map(l=>l.y)));
 const [main,next]=[...frame.landmarks].sort((a,b)=>area(b)-area(a));
 // The model sometimes reports the same person twice. Two outlines that mostly overlap are one person, not two.
 const box=(p:Landmark[])=>[Math.min(...p.map(l=>l.x)),Math.min(...p.map(l=>l.y)),Math.max(...p.map(l=>l.x)),Math.max(...p.map(l=>l.y))];
 const [a,b]=[box(main),box(next)],overlap=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0]))*Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
 if(!(area(next)<area(main)*.35||overlap>.6*area(next)))return frame;
 // The 3D points come in the same order as the picture's, so keep the same person's.
 const at=frame.landmarks.indexOf(main),w=frame.worldLandmarks?.[at];
 return {...frame,landmarks:[main],...(frame.worldLandmarks?{worldLandmarks:w?[w]:[]}:{})};
}
export function angle(a:Landmark,b:Landmark,c:Landmark){const ux=a.x-b.x,uy=a.y-b.y,vx=c.x-b.x,vy=c.y-b.y;const n=Math.hypot(ux,uy)*Math.hypot(vx,vy);return n<.0001?NaN:Math.acos(Math.min(1,Math.max(-1,(ux*vx+uy*vy)/n)))*180/Math.PI;}
export function confidence(points:Landmark[],ids:number[]){return Math.min(...ids.map(i=>Math.min(points[i]?.visibility??0,points[i]?.presence??1)));}
export function visible(frame:PoseFrame,ids:number[]){return ids.every(i=>{const p=frame.landmarks[0]?.[i];return p&&p.x>.025&&p.x<.975&&p.y>.025&&p.y<.975;});}
/** The joint angle at b in 3D (world landmarks, metres): the same from any camera angle and distance. */
export function angle3(a:Landmark,b:Landmark,c:Landmark){
 const u=[a.x-b.x,a.y-b.y,(a.z??0)-(b.z??0)],v=[c.x-b.x,c.y-b.y,(c.z??0)-(b.z??0)],n=Math.hypot(...u)*Math.hypot(...v);
 return n<1e-6?NaN:Math.acos(Math.min(1,Math.max(-1,(u[0]*v[0]+u[1]*v[1]+u[2]*v[2])/n)))*180/Math.PI;
}
/** How squarely the plane through a, b and c faces the camera, 0 to 1: at 1 the limb bends across the picture and its on-screen angle
 *  is exact; at 0 it bends towards or away from the camera and the on-screen angle says little. From world landmarks. */
export function facesCamera(a:Landmark,b:Landmark,c:Landmark){
 const u=[a.x-b.x,a.y-b.y,(a.z??0)-(b.z??0)],v=[c.x-b.x,c.y-b.y,(c.z??0)-(b.z??0)];
 const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...n);
 return len<1e-6?NaN:Math.abs(n[2])/len;
}
/** The world landmarks of the person, when the model gave them and they look sane. */
export function world(frame:PoseFrame):Landmark[]|null{
 const w=frame.worldLandmarks?.[0];
 return w&&w.length===33&&w.every(l=>[l.x,l.y,l.z??0].every(Number.isFinite))?w:null;
}
