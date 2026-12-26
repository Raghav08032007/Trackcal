import { fireEvent,render,screen } from "@testing-library/react";
import { it,expect,vi } from "vitest";
import { foodHistoryCsv,parseFoodHistory,mergeFoodHistory } from "../src/lib/food-history";
import { HistoryExport } from "../src/components/history-export";
const meal={name:'Rice, "beans"',time:'01:05 PM',calories:400,protein:20,carbs:50,fat:12,method:'Manual entry'};
it('exports a selected range with quoted names and normalized clock times that reimports without duplicates',()=>{
  const entries={'trackcal:journal:2026-10-23':[meal], 'trackcal:journal:2026-10-22':[meal], 'trackcal:target:calories':2000};
  const csv=foodHistoryCsv(entries,'2026-10-23','2026-10-23');const rows=parseFoodHistory(csv);
  expect(rows).toHaveLength(1);expect(rows[0].meal).toMatchObject({...meal,time:'13:05',method:'Reviewed CSV import'});
  const imported=mergeFoodHistory({},rows);expect(mergeFoodHistory(imported.entries,rows).duplicates).toBe(1);
  expect(mergeFoodHistory(entries,rows).duplicates).toBe(1);
  expect(csv).not.toContain('2000');
});
it('protects formula-like names and refuses empty, malformed or reversed exports',()=>{
  const entry={'trackcal:journal:2026-10-23':[{...meal,name:'=HYPERLINK("bad")'}]};
  // In the file, a spreadsheet sees text, not a formula; back in TrackCal the name is the one it was, so it isn't added twice.
  const csv=foodHistoryCsv(entry,'2026-10-23','2026-10-23');expect(csv).toContain(`"'=HYPERLINK(""bad"")"`);
  const rows=parseFoodHistory(csv);expect(rows[0].meal.name).toBe('=HYPERLINK("bad")');expect(mergeFoodHistory(entry,rows).duplicates).toBe(1);
  for(const [entries,from,to] of [[{},'2026-10-23','2026-10-23'],[entry,'2026-10-24','2026-10-23'],[entry,'2026-02-30','2026-10-23'],[{'trackcal:journal:2026-10-23':[{...meal,time:'bad'}]},'2026-10-23','2026-10-23']] as const)expect(()=>foodHistoryCsv(entries,from,to)).toThrow();
});
it('downloads only guest workspace meals and leaves stored data unchanged',()=>{
  localStorage.setItem('trackcal:journal:2026-10-23',JSON.stringify([meal]));
  localStorage.setItem('trackcal:account:another:trackcal:journal:2026-10-23',JSON.stringify([{...meal,name:'Private other account'}]));
  const before=localStorage.getItem('trackcal:journal:2026-10-23');const click=vi.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
  render(<HistoryExport/>);fireEvent.change(screen.getByLabelText('Export from'),{target:{value:'2026-10-23'}});fireEvent.change(screen.getByLabelText('Export through'),{target:{value:'2026-10-23'}});fireEvent.click(screen.getByRole('button',{name:'Download food history CSV'}));
  expect(screen.getByRole('status').textContent).toContain('CSV downloaded');expect(click).toHaveBeenCalledOnce();expect(localStorage.getItem('trackcal:journal:2026-10-23')).toBe(before);click.mockRestore();
});

it('reads files from other spreadsheets: European decimals, 12-hour times, and an empty file says what is wrong',()=>{
  const eu=parseFoodHistory('date;time;name;calories;protein;carbs;fat\n2026-12-20;8:05;Idli;120,5;4,2;24;1');
  expect(eu[0].meal).toMatchObject({name:'Idli',time:'08:05',calories:120.5,protein:4.2,carbs:24,fat:1});
  expect(parseFoodHistory('date,time,name,calories,protein,carbs,fat\n2026-12-20,1:05 PM,Idli,120,4,24,1')[0].meal.time).toBe('13:05');
  expect(()=>parseFoodHistory('date,time,name,calories,protein,carbs,fat\n2026-12-20,08:00,Idli,"120,5",4,24,1')).toThrow(/calories/);   // a comma file keeps commas out of numbers
  expect(()=>parseFoodHistory('')).toThrow('Import between 1 and 5,000 meal rows.');
  expect(()=>parseFoodHistory('date,time,name,calories,protein,carbs,fat\n2026-12-20,25:00,Idli,120,4,24,1')).toThrow(/Row 2/);
});
