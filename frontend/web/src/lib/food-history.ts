import { t } from "@/lib/i18n";
import Papa from "papaparse";
import type { MealLog } from "@/components/journal-tools";
import { validStoredValue } from "./storage-validation";
export type ImportedMeal = {date:string;meal:MealLog};
/** A meal time as HH:MM (24-hour), from "13:05", "8:30" or "1:05 PM" (older entries and other apps write 12-hour times); null if it isn't one. */
function clock(time:string):string|null{
  const match=time.trim().match(/^(\d{1,2}):(\d{2})(?:\s*([ap])\.?m\.?)?$/i);
  if(!match||Number(match[2])>59||Number(match[1])>(match[3]?12:23)||(match[3]&&Number(match[1])<1))return null;
  const hour=match[3]?(Number(match[1])%12)+(match[3].toLowerCase()==="p"?12:0):Number(match[1]);
  return `${String(hour).padStart(2,"0")}:${match[2]}`;
}
export function foodHistoryCsv(entries:Record<string,unknown>,from:string,to:string):string{
  const validDate=(date:string)=>/^\d{4}-\d{2}-\d{2}$/.test(date)&&Number.isFinite(Date.parse(date+"T00:00:00Z"))&&new Date(date+"T00:00:00Z").toISOString().slice(0,10)===date;
  if(!validDate(from)||!validDate(to)||from>to)throw new Error(t("Choose a valid start and end date in order."));
  const rows:Record<string,string|number>[]=[];
  for(const key of Object.keys(entries).sort()){
    if(!key.startsWith("trackcal:journal:"))continue;
    const date=key.slice("trackcal:journal:".length);
    if(date<from||date>to)continue;
    if(!validDate(date)||!validStoredValue(key,entries[key]))throw new Error(t("Recover invalid journal data for {date} before exporting.", { date }));
    for(const meal of entries[key] as MealLog[]){
      // Older manual entries use localized 12-hour strings. Preserve the clock time.
      const time=clock(meal.time);
      if(!time)throw new Error(t("Review the meal time for {name} on {date} before exporting.", { name: meal.name, date }));
      rows.push({date,time,name:meal.name,calories:meal.calories,protein:meal.protein,carbs:meal.carbs,fat:meal.fat});
    }
  }
  if(!rows.length)throw new Error(t("No meals in this workspace for the selected dates."));
  if(rows.length>5000)throw new Error(t("Select a shorter range of at most 5,000 meals."));
  const csv=Papa.unparse(rows,{escapeFormulae:true});
  // Validate against the same import contract; never silently drop invalid meals.
  parseFoodHistory(csv);
  return csv;
}
export function parseFoodHistory(text:string):ImportedMeal[]{
  if(new TextEncoder().encode(text).length>2_000_000)throw new Error(t("CSV must be under 2 MB."));
  if(!text.trim())throw new Error(t("Import between 1 and 5,000 meal rows."));
  const result=Papa.parse<Record<string,string>>(text,{header:true,skipEmptyLines:"greedy",transformHeader:header=>header.trim().toLowerCase()});
  if(result.errors.length)throw new Error(t("CSV could not be read: {message}", { message: result.errors[0].message }));
  if(!result.data.length||result.data.length>5000)throw new Error(t("Import between 1 and 5,000 meal rows."));
  // Spreadsheets in much of Europe separate columns with ";" and write decimals with a comma (120,5).
  const decimalComma=result.meta.delimiter!==",";
  return result.data.map((row,index)=>{
    // The export puts ' before a name that starts like a formula (=, +, -, @), so a spreadsheet shows it as text; here it is text
    // already, so that mark comes off and the meal matches the one it came from.
    const date=(row.date||"").trim(),name=(row.name||row.food||"").trim().replace(/^'(?=[=+\-@\t\r])/,""),time=clock(row.time||"12:00");
    if(!/^\d{4}-\d{2}-\d{2}$/.test(date||"")||!Number.isFinite(Date.parse(date+"T00:00:00Z"))||new Date(date+"T00:00:00Z").toISOString().slice(0,10)!==date||!name||name.length>200||!time)throw new Error(t("Row {n}: use a valid YYYY-MM-DD date, food name and HH:MM time.", { n: index+2 }));
    const nutrients=Object.fromEntries(["calories","protein","carbs","fat"].map(key=>{const typed=(row[key]??row[key+"_g"]??"").trim(),raw=decimalComma?typed.replace(/^(\d+),(\d+)$/,"$1.$2"):typed;const value=Number(raw);if(!raw||!Number.isFinite(value)||value<0||value>20000)throw new Error(t("Row {n}: confirm {key}; all four nutrition fields are required.", { n: index+2, key }));return [key,value];})) as Pick<MealLog,"calories"|"protein"|"carbs"|"fat">;
    return {date,meal:{name,time,...nutrients,method:"Reviewed CSV import"}};
  });
}
function fingerprint(meal:MealLog){
  const time=clock(meal.time)??meal.time;
  return JSON.stringify([meal.name.trim().toLowerCase(),time,meal.calories,meal.protein,meal.carbs,meal.fat]);
}
export function mergeFoodHistory(entries:Record<string,unknown>,rows:ImportedMeal[]){
  const result={...entries};let added=0,duplicates=0;
  for(const {date,meal} of rows){const key=`trackcal:journal:${date}`,existing=(result[key]||[]) as MealLog[];
    if(existing.some(item=>fingerprint(item)===fingerprint(meal))){duplicates++;continue;}
    result[key]=[...existing,meal];added++;
  }
  return {entries:result,added,duplicates};
}
