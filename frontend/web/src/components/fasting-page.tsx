import { t } from "@/lib/i18n";
import {useEffect,useState} from 'react';
import Link from '@/lib/navigation';
import {useAccount} from './account-session';
import {FastingTimer} from './gym-tools';
import {personalRequest,type PersonalState} from '@/lib/personalization';
import {PHASES,PHASE_NOTE} from '@/lib/fasting-phases';

export function FastingPage(){
 const {ready,user}=useAccount(),[minor,setMinor]=useState(true);
 useEffect(()=>{if(!user)return;let live=true;personalRequest<PersonalState>('state').then(state=>{if(live)setMinor(!!state.minor_account);}).catch(()=>{});return()=>{live=false;};},[user]);
 if(!ready)return <main className="account-loading">{t("Opening fasting…")}</main>;
 if(!user)return <main className="account-page"><section className="account-card"><h1>{t("Fasting")}</h1><p>{t("Sign in to use the fasting timer.")}</p><div className="gate-actions"><Link className="gate-primary" href="/login">{t("Sign in")}</Link></div></section></main>;
 return <main className="wellness-page fasting-page"><section className="camera-intro"><span className="eyebrow">{t("YOUR CUSTOMS, YOUR PACE")}</span><h1>{t("Fasting")}</h1><p>{t("A timer and food guide for time-based and religious fasts.")}</p></section>
  {minor?<section className="account-card"><p>{t("The fasting timer is for adults only.")}</p></section>:<><FastingTimer/>
  <section className="account-card"><h2>{t("What happens in your body")}</h2><ol className="fast-phases">{PHASES.map((p,i)=><li key={p.from}><span className="fast-hours">{i<PHASES.length-1?t("{from}–{to} h", { from: p.from, to: PHASES[i+1].from }):t("{from} h and more", { from: p.from })}</span><strong>{t(p.title)}</strong><p>{t(p.text)}</p></li>)}</ol><p className="account-fine">{t(PHASE_NOTE)}</p></section></>}
 </main>;
}
