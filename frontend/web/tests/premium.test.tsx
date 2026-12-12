import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {it,expect,vi,beforeEach,afterEach} from 'vitest';
vi.mock('../src/components/account-session',()=>({useAccount:()=>({user:{id:'p5-member'},ready:true}),useWorkspaceScope:()=>'p5-member'}));
import Premium from '../src/app/premium/page';
import {PremiumNotice} from '../src/components/premium-notice';
import Invoice from '../src/app/invoice/page';
import {guessCurrency,money} from '../src/lib/billing';
const P=(INR:number,USD:number,EUR:number,GBP:number)=>({INR,USD,EUR,GBP});
const plans={billing_enabled:true,currency:'INR',currencies:['INR','USD','EUR','GBP'],trial_days:7,refund_days:7,premium_features:['More AI estimates (100 a day instead of 15)'],
 plus_features:['Everything in Premium','Unlimited AI grocery lists and meal plans'],no_ads:'No ads in your diary, Today or feed, on any plan, free or paid. Partner offers stay on the Rewards page, only if you open it, and never use your health data. We never sell your data.',always_free:['Camera rep counting'],note:'Cancel any time.',
 plans:{free:{name:'Free'},premium_monthly:{name:'Premium',tier:'premium',kind:'subscription',label:'₹99 a month',amount_paise:9900,period:'monthly',prices:P(9900,299,299,249)},
  premium_annual:{name:'Premium',tier:'premium',kind:'subscription',label:'₹799 a year',amount_paise:79900,period:'yearly',prices:P(79900,2499,2499,2199)},
  plus_monthly:{name:'Premium+',tier:'plus',kind:'subscription',label:'₹199 a month',amount_paise:19900,period:'monthly',prices:P(19900,599,549,499)},
  plus_annual:{name:'Premium+',tier:'plus',kind:'subscription',label:'₹1,599 a year',amount_paise:159900,period:'yearly',prices:P(159900,4799,4499,3999)},
  premium_lifetime:{name:'Premium',tier:'premium',kind:'lifetime',label:'₹2,999 once',amount_paise:299900,period:'lifetime',prices:P(299900,8999,8499,7499)}}};
const free={billing_enabled:true,premium:false,plan:'free',status:'free',ai_daily_limit:15,priority_booking:false,premium_accessories:[],trial_ends_at:null,current_period_end:null,cancelled_at:null,trial_available:true,checkout_configured:true};
const trialing={...free,premium:true,plan:'premium_monthly',status:'trialing',ai_daily_limit:100,trial_ends_at:'2026-11-05T10:00:00Z',trial_available:false};
type Options={key:string;subscription_id?:string;order_id?:string;amount?:number;currency?:string;handler:(r:object)=>void;modal:{ondismiss:()=>void}};
let opened:Options|null=null;const failHandlers:((e:object)=>void)[]=[];
beforeEach(()=>{localStorage.setItem('trackcal:currency','INR');opened=null;failHandlers.length=0;window.Razorpay=class{constructor(public options:Options){}open(){opened=this.options;}on(_e:string,h:(e:object)=>void){failHandlers.push(h);}} as unknown as typeof window.Razorpay;});
afterEach(()=>{vi.unstubAllGlobals();delete window.Razorpay;localStorage.clear();});
function api(status:object,extra:(url:string,o?:RequestInit)=>Response|null=()=>null){
 const fetcher=vi.fn(async(url:string,o?:RequestInit)=>extra(url,o)??(url.endsWith('/plans')?Response.json(plans):url.endsWith('/status')?Response.json(status):url.endsWith('/history')?Response.json({payments:[]}):
  url.endsWith('/checkout')?Response.json({subscription_id:'sub_test123',key_id:'rzp_test_fake',trial_days:7,name:'TrackCal Premium',description:'₹99 a month after a 7-day free trial',prefill:{email:'qa@example.com'}}):
  url.endsWith('/verify')?Response.json(trialing):url.endsWith('/cancel')?Response.json({...trialing,status:'cancelled',cancelled_at:'2026-10-30T00:00:00Z'}):Response.json({})));
 vi.stubGlobal('fetch',fetcher);return fetcher;
}
it('says so plainly when Premium is switched off',async()=>{
 api(free,url=>url.endsWith('/plans')?Response.json({billing_enabled:false,currency:'USD',plans:{free:{name:'Free'}}}):null);render(<Premium/>);
 await screen.findByRole('heading',{name:"Premium isn't available yet"});
});
it('shows prices, the saving, the trial terms and what stays free, before anything opens',async()=>{
 api(free);render(<Premium/>);await screen.findByRole('heading',{name:/₹99/});
 expect(screen.getByText('Save 33%')).toBeTruthy();expect(screen.getAllByText(/7 days free, then ₹99 a month\. Cancel any time before the trial ends and you won't be charged\./)).toHaveLength(1);
 expect(screen.getByText('Camera rep counting')).toBeTruthy();expect(opened).toBeNull();
});
it('opens Razorpay on a tap and has the server verify the payment before showing Premium',async()=>{
 const fetcher=api(free);render(<Premium/>);fireEvent.click((await screen.findAllByRole('button',{name:'Start free trial'}))[0]);
 await waitFor(()=>expect(opened).not.toBeNull());expect(opened).toMatchObject({key:'rzp_test_fake',subscription_id:'sub_test123'});
 opened!.handler({razorpay_payment_id:'pay_1',razorpay_subscription_id:'sub_test123',razorpay_signature:'sig'});
 await screen.findByText(/Your free trial runs until/);
 const verify=fetcher.mock.calls.find(([u])=>String(u).endsWith('/verify'))!;expect(JSON.parse(verify[1]!.body as string)).toEqual({razorpay_payment_id:'pay_1',razorpay_subscription_id:'sub_test123',razorpay_signature:'sig'});
 expect(screen.getByRole('heading',{name:"You're on the free trial"})).toBeTruthy();expect(screen.getByText(/unless you cancel before then/)).toBeTruthy();
});
it('closing Razorpay changes nothing; a failed payment says nothing was charged',async()=>{
 api(free);render(<Premium/>);fireEvent.click((await screen.findAllByRole('button',{name:'Start free trial'}))[0]);await waitFor(()=>expect(opened).not.toBeNull());
 opened!.modal.ondismiss();await waitFor(()=>expect(screen.getAllByRole('button',{name:'Start free trial'})[0].hasAttribute('disabled')).toBe(false));expect(screen.queryByRole('alert')).toBeNull();
 fireEvent.click(screen.getAllByRole('button',{name:'Start free trial'})[0]);await waitFor(()=>expect(failHandlers.length).toBe(2));
 failHandlers[1]({error:{description:'Card declined. You have not been charged.'}});await screen.findByText('Card declined. You have not been charged.');
});
it('cancelling asks once, then shows until when Premium stays',async()=>{
 const fetcher=api(trialing);render(<Premium/>);fireEvent.click(await screen.findByRole('button',{name:'Cancel Premium'}));
 expect(fetcher.mock.calls.some(([u])=>String(u).endsWith('/cancel'))).toBe(false);
 fireEvent.click(screen.getByRole('button',{name:'Yes, cancel Premium'}));await screen.findByText(/Cancelled\. You keep Premium until/);
});
it('reminds about the first charge when the trial ends within two days',async()=>{
 api({...trialing,trial_ends_at:new Date(Date.now()+86400000).toISOString()});render(<PremiumNotice/>);
 await screen.findByText(/Your free trial ends on/);expect(screen.getByText(/charged then unless you cancel/)).toBeTruthy();
});
it('a slow page-load status never overwrites a newer checkout result',async()=>{
 let release:()=>void=()=>{};const late=new Promise<void>(r=>{release=r;});
 api(free);
 const base=globalThis.fetch as unknown as (u:string,o?:RequestInit)=>Promise<Response>;
 vi.stubGlobal('fetch',vi.fn(async(u:string,o?:RequestInit)=>{if(u.endsWith('/status')){await late;return Response.json(free);}return base(u,o);}));
 render(<Premium/>);fireEvent.click((await screen.findAllByRole('button',{name:'Start free trial'}))[0]);await waitFor(()=>expect(opened).not.toBeNull());
 opened!.handler({razorpay_payment_id:'pay_1',razorpay_subscription_id:'sub_test123',razorpay_signature:'sig'});
 await screen.findByRole('heading',{name:"You're on the free trial"});
 release();await new Promise(r=>setTimeout(r,50));
 expect(screen.getByRole('heading',{name:"You're on the free trial"})).toBeTruthy();
});

const active={...free,premium:true,plan:'premium_monthly',status:'active',ai_daily_limit:100,current_period_end:'2026-12-20T00:00:00Z',trial_ends_at:'2026-11-05T10:00:00Z',trial_available:false,currency:'INR',scheduled_plan:null,
 refund:{amount:9900,currency:'INR',until:'2026-12-10T00:00:00Z'}};
it('offers Premium, Premium+ and Premium for life side by side, in the chosen currency, with the no-ads promise',async()=>{
 api(free);render(<Premium/>);await screen.findByRole('heading',{name:/₹99/});
 expect(screen.getByRole('heading',{name:/₹199/})).toBeTruthy();expect(screen.getByRole('heading',{name:/₹2,999/})).toBeTruthy();
 expect(screen.getByText('Unlimited AI grocery lists and meal plans')).toBeTruthy();expect(screen.getByText('Our no-ads promise')).toBeTruthy();
 expect(screen.getByText(/Prices include GST/)).toBeTruthy();
 fireEvent.change(screen.getByLabelText('Currency'),{target:{value:'GBP'}});
 expect(screen.getByRole('heading',{name:/£2\.49/})).toBeTruthy();expect(screen.getByText(/Paid by card/)).toBeTruthy();expect(localStorage.getItem('trackcal:currency')).toBe('GBP');
 fireEvent.click(screen.getByRole('button',{name:/Yearly/}));expect(screen.getByRole('heading',{name:/£21\.99/})).toBeTruthy();
});
it('buys Premium for life as a one-time order and sends the order signature to be checked',async()=>{
 const fetcher=api(free,url=>url.endsWith('/checkout')?Response.json({order_id:'order_1',amount:299900,currency:'INR',key_id:'rzp_test_fake',name:'TrackCal Premium',description:'Premium for life',prefill:{email:'qa@example.com'}})
  :url.endsWith('/verify')?Response.json({...active,lifetime:true,refund:null}):null);
 render(<Premium/>);fireEvent.click(await screen.findByRole('button',{name:'Buy Premium for life'}));
 await waitFor(()=>expect(opened).not.toBeNull());expect(opened).toMatchObject({order_id:'order_1',amount:299900,currency:'INR'});expect(opened!.subscription_id).toBeUndefined();
 const checkout=fetcher.mock.calls.find(([u])=>String(u).endsWith('/checkout'))!;expect(JSON.parse(checkout[1]!.body as string)).toEqual({plan:'premium_lifetime',currency:'INR'});
 opened!.handler({razorpay_payment_id:'pay_9',razorpay_order_id:'order_1',razorpay_signature:'sig'});
 await screen.findByRole('heading',{name:'You have Premium for life'});expect(screen.queryByRole('button',{name:'Cancel Premium'})).toBeNull();
 const verify=fetcher.mock.calls.find(([u])=>String(u).endsWith('/verify'))!;expect(JSON.parse(verify[1]!.body as string)).toEqual({razorpay_payment_id:'pay_9',razorpay_order_id:'order_1',razorpay_signature:'sig'});
});
it('a refund within 7 days asks once, then ends the plan',async()=>{
 const fetcher=api(active,url=>url.endsWith('/refund')?Response.json({...free,trial_available:false}):null);render(<Premium/>);
 await screen.findByText(/You can have all ₹99 back until/);fireEvent.click(screen.getByRole('button',{name:'Get a refund'}));
 expect(fetcher.mock.calls.some(([u])=>String(u).endsWith('/refund'))).toBe(false);
 fireEvent.click(screen.getByRole('button',{name:'Yes, refund me'}));await screen.findByText(/Refunded\. The money is on its way back/);
});
it('changing plan says when it starts and what it will cost before anything changes',async()=>{
 const fetcher=api(active,url=>url.endsWith('/switch')?Response.json({...active,scheduled_plan:'plus_monthly'}):null);render(<Premium/>);
 fireEvent.click(await screen.findByRole('button',{name:/Premium\+, monthly · ₹199 a month/}));
 expect(screen.getByText(/you'll pay ₹199 a month for Premium\+, monthly\. Change it\?/)).toBeTruthy();
 fireEvent.click(screen.getByRole('button',{name:'Yes, change it'}));await screen.findByText(/Done\. From .* your plan is Premium\+, monthly\./);
 const body=JSON.parse(fetcher.mock.calls.find(([u])=>String(u).endsWith('/switch'))![1]!.body as string);expect(body).toEqual({plan:'plus_monthly'});
});
it('lists payments with links to their invoice and credit note, and checks a GSTIN before saving it',async()=>{
 const fetcher=api(active,url=>url.endsWith('/history')?Response.json({payments:[{id:'p1',amount:99,amount_minor:9900,currency:'INR',status:'refunded',kind:'subscription',plan:'premium_monthly',refunded:9900,created_at:'2026-12-01T00:00:00Z',invoice_id:'inv-1',credit_note_id:'cn-1'}]})
  :url.endsWith('/billing-details')?Response.json({legal_name:null,address:null,state_code:null,gstin:null}):null);
 render(<Premium/>);expect((await screen.findByRole('link',{name:'Invoice'})).getAttribute('href')).toBe('/invoice?id=inv-1');
 expect(screen.getByRole('link',{name:'Credit note'}).getAttribute('href')).toBe('/invoice?id=cn-1');expect(screen.getByText('Refunded ₹99')).toBeTruthy();
 fireEvent.change(screen.getByLabelText('GSTIN (if you have one)'),{target:{value:'1234'}});fireEvent.click(screen.getByRole('button',{name:'Save details'}));
 await screen.findByText('A GSTIN is 15 characters, like 29ABCDE1234F1Z5.');
 expect(fetcher.mock.calls.some(([u,o])=>String(u).endsWith('/billing-details')&&o?.method==='POST')).toBe(false);
});
it('shows a GST invoice with the CGST and SGST split, and an export invoice without GST',async()=>{
 window.history.pushState({},'','/invoice?id=inv-1');
 const seller={name:'TrackCal Labs',address:'1 MG Road, Bengaluru',state_code:'29',gstin:'29ABCDE1234F1Z5',sac:'998439',lut:'AD290000000001',email:'billing@example.com'};
 const intra={id:'inv-1',number:'TC/2627/000001',kind:'invoice',issued_at:'2026-12-01T00:00:00Z',description:'TrackCal Premium, monthly',currency:'INR',total:9900,taxable:8390,cgst:755,sgst:755,igst:0,gst_rate:18,tax_mode:'intra',original_id:null,
  seller,buyer:{name:'Asha',email:'asha@example.com',address:null,state_code:'29',gstin:null,country:'IN'}};
 api(active,url=>url.includes('/invoices/')?Response.json(intra):null);const {unmount}=render(<Invoice/>);
 await screen.findByRole('heading',{name:'Tax invoice'});expect(screen.getByText('TC/2627/000001')).toBeTruthy();expect(screen.getByText('CGST 9%')).toBeTruthy();expect(screen.getByText('SGST 9%')).toBeTruthy();
 expect(screen.getByText('₹99')).toBeTruthy();expect(screen.getByText('Karnataka (29)')).toBeTruthy();unmount();
 api(active,url=>url.includes('/invoices/')?Response.json({...intra,currency:'USD',total:299,taxable:299,cgst:0,sgst:0,tax_mode:'export',buyer:{...intra.buyer,state_code:null,country:'US'}}):null);render(<Invoice/>);
 await screen.findByRole('heading',{name:'Invoice'});expect(screen.queryByText(/CGST/)).toBeNull();expect(screen.getByText(/Export of services under LUT AD290000000001/)).toBeTruthy();
 window.history.pushState({},'','/');
});
it('guesses a currency from the time zone and formats money without needless decimals',()=>{
 expect(guessCurrency('Asia/Kolkata')).toBe('INR');expect(guessCurrency('Europe/London')).toBe('GBP');expect(guessCurrency('Europe/Berlin')).toBe('EUR');expect(guessCurrency('America/New_York')).toBe('USD');
 expect(money(9900,'INR')).toBe('₹99');expect(money(299,'USD')).toBe('$2.99');
});
