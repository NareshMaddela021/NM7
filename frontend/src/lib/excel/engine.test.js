// nm7 spreadsheet engine: every answer here is what Excel (Microsoft 365) gives for the same formula on the same cells.
// The course's lessons, Try it and practice tasks are all judged by this engine, so it must agree with Excel.
import { describe, expect, it } from 'vitest';
import { makeSheet, evaluateIn } from './sheet';
import { parse, print, refsOf, shiftFormula, tokenize, normalize, functionsOf } from './formula';
import { explain } from './explain';
import { colIndex, colName, cycleRef, parseRef, refText } from './refs';
import { formatValue, fromSerial, serial } from './values';
import { FUNCTION_NAMES } from './functions';

const DATA = {
  rows: [
    ['Name', 'City', 'Sales', 'Joined', 'Grade', 'Code'],
    ['Asha', 'Pune', 1200, '2024-01-15', 'A', ' asha k '],
    ['Ravi', 'Delhi', 800, '2023-07-01', 'B', 'ravi-22'],
    ['Meena', 'Pune', 1500, '2022-03-31', 'A', 'MEENA'],
    ['Kiran', 'Chennai', 400, '2025-11-30', 'C', 'kiran'],
    ['Sita', 'Delhi', null, '2021-02-28', 'B', 'sita s'],
  ],
  today: '2026-04-15',
};
const sheet = () => makeSheet(DATA);
const ev = (f, s = sheet()) => { const v = evaluateIn(s, f, 'H1'); return v?.rows ? v.rows : v; };
const err = (f) => ev(f)?.code;

describe('references', () => {
  it('reads and writes addresses with $', () => {
    expect(colName(0)).toBe('A');
    expect(colName(25)).toBe('Z');
    expect(colName(26)).toBe('AA');
    expect(colIndex('AB')).toBe(27);
    expect(parseRef('$B$12')).toEqual({ col: 1, row: 11, absCol: true, absRow: true });
    expect(refText(parseRef('c$3'))).toBe('C$3');
  });
  it('F4 cycles F1, $F$1, F$1, $F1, F1', () => {
    let r = parseRef('F1');
    const seen = [];
    for (let k = 0; k < 4; k += 1) { r = cycleRef(r); seen.push(refText(r)); }
    expect(seen).toEqual(['$F$1', 'F$1', '$F1', 'F1']);
  });
  it('fill down and right move only the parts without $', () => {
    expect(shiftFormula('=B2*C2*F1', 1, 0)).toBe('=B3*C3*F2');
    expect(shiftFormula('=B2*C2*$F$1', 3, 0)).toBe('=B5*C5*$F$1');
    expect(shiftFormula('=$A2*B$1', 2, 3)).toBe('=$A4*E$1');
    expect(shiftFormula('=SUM(B2:B5)', 0, 1)).toBe('=SUM(C2:C5)');
    expect(shiftFormula('=SUM($B$2:B2)', 2, 0)).toBe('=SUM($B$2:B4)');
    expect(shiftFormula('=A2&" A1 "', 1, 0)).toBe('=A3&" A1 "'); // text in quotes never moves
    expect(shiftFormula('=A1', -1, 0)).toBe('=#REF!');
    expect(shiftFormula('=VLOOKUP(A2,$E:$F,2,FALSE)', 1, 1)).toBe('=VLOOKUP(B3,$E:$F,2,FALSE)');
  });
  it('finds the references and functions of a formula', () => {
    expect(refsOf('=SUM(B2:B5)*$F$1').map((r) => r.text)).toEqual(['B2:B5', '$F$1']);
    expect(functionsOf('=ROUND(SUM(A1:A3),0)')).toEqual(['ROUND', 'SUM']);
    expect(normalize('=sum(b2:b5)&"text b2"')).toBe('=SUM(B2:B5)&"text b2"');
    expect(tokenize('=LOG10(A1)')[0].t).toBe('fn');
  });
});

describe('operators and order', () => {
  it.each([
    ['=2+3*4', 14], ['=(2+3)*4', 20], ['=-2^2', 4], ['=2^3^2', 64], ['=10/4', 2.5], ['=50%*200', 100],
    ['=1+"2"', 3], ['="3"*"4"', 12], ['=TRUE+1', 2], ['=0.1+0.2=0.3', true], ['="a"="A"', true], ['="Apple"<"banana"', true],
    ['=5&"kg"', '5kg'], ['=1/3&""', '0.333333333333333'], ['=TRUE&""', 'TRUE'], ['=10>9', true], ['="10">9', true], ['=G1+5', 5],
    ['=G1=""', true], ['=G1=0', true], ['=2*-3', -6],
  ])('%s is %s', (f, want) => expect(ev(f)).toBe(want));
  it('gives Excel errors', () => {
    expect(err('=1/0')).toBe('#DIV/0!');
    expect(err('="a"+1')).toBe('#VALUE!');
    expect(err('=NOSUCH(1)')).toBe('#NAME?');
    expect(err('=SQRT(-1)')).toBe('#NUM!');
    expect(err('=(1/0)+NA()')).toBe('#DIV/0!');
  });
  it('prints a formula back the way it was written', () => {
    expect(print(parse('=SUM(B2:B5)*(1-$H$1)'))).toBe('SUM(B2:B5)*(1-$H$1)');
    expect(print(parse('=IF(A1>=50,"Pass","Fail")'))).toBe('IF(A1>=50,"Pass","Fail")');
  });
});

describe('core functions', () => {
  it.each([
    ['=SUM(C2:C6)', 3900], ['=AVERAGE(C2:C6)', 975], ['=MIN(C2:C6)', 400], ['=MAX(C2:C6)', 1500], ['=COUNT(C2:C6)', 4],
    ['=COUNTA(A2:A6)', 5], ['=COUNTA(C2:C6)', 4], ['=COUNTBLANK(C2:C6)', 1], ['=SUM(A1:C3)', 2000], ['=SUM(1,"2",TRUE)', 4],
    ['=MEDIAN(C2:C6)', 1000], ['=LARGE(C2:C6,2)', 1200], ['=SMALL(C2:C6,1)', 400], ['=RANK(800,C2:C6)', 3], ['=RANK.EQ(800,C2:C6,1)', 2],
    ['=SUMPRODUCT((B2:B6="Pune")*C2:C6)', 2700], ['=PRODUCT(2,3,4)', 24],
    ['=ROUND(2.675,2)', 2.68], ['=ROUND(-2.5,0)', -3], ['=ROUND(1234.5,-2)', 1200], ['=ROUNDUP(3.21,1)', 3.3], ['=ROUNDDOWN(3.29,1)', 3.2],
    ['=INT(-3.5)', -4], ['=TRUNC(-3.5)', -3], ['=MOD(10,3)', 1], ['=MOD(-10,3)', 2], ['=ABS(-7)', 7], ['=POWER(2,10)', 1024], ['=SQRT(144)', 12],
    ['=CEILING(41,5)', 45], ['=FLOOR(44,5)', 40],
  ])('%s is %s', (f, want) => expect(ev(f)).toBeCloseTo(want, 9));
  it('AVERAGE of nothing is #DIV/0!', () => expect(err('=AVERAGE(G1:G5)')).toBe('#DIV/0!'));
  it.each([
    ['=IF(C2>=1000,"Bonus","No bonus")', 'Bonus'], ['=IF(C3>=1000,"Bonus")', false], ['=IF(C6,"x","blank")', 'blank'],
    ['=AND(C2>1000,B2="Pune")', true], ['=OR(C5>1000,B5="Pune")', false], ['=NOT(C2>1000)', false],
    ['=IF(C3>=1000,"High",IF(C3>=500,"Medium","Low"))', 'Medium'], ['=IFS(C5>=1000,"High",C5>=500,"Medium",TRUE,"Low")', 'Low'],
    ['=IFERROR(1/0,"none")', 'none'], ['=IFNA(VLOOKUP("Zoya",A2:C6,3,FALSE),"Not found")', 'Not found'],
    ['=SWITCH(E3,"A","Top","B","Good","Other")', 'Good'], ['=CHOOSE(2,"x","y","z")', 'y'], ['=XOR(TRUE,TRUE)', false],
    ['=ISBLANK(C6)', true], ['=ISNUMBER(D2)', true], ['=ISTEXT(A2)', true], ['=ISERROR(1/0)', true], ['=ISNA(NA())', true],
  ])('%s is %s', (f, want) => expect(ev(f)).toEqual(want));
  it('IFS with no true test is #N/A, AND of text is #VALUE!', () => {
    expect(err('=IFS(C2<0,"neg")')).toBe('#N/A');
    expect(err('=AND("yes")')).toBe('#VALUE!');
  });
});

describe('text functions', () => {
  it.each([
    ['=LEFT(A2,2)', 'As'], ['=RIGHT(A3,3)', 'avi'], ['=MID(A4,2,3)', 'een'], ['=LEN(F2)', 8], ['=LEN(TRIM(F2))', 6], ['=TRIM("  a   b  ")', 'a b'],
    ['=UPPER(A2)', 'ASHA'], ['=LOWER(F4)', 'meena'], ['=PROPER("sita s")', 'Sita S'], ['=PROPER("o\'neil 2nd")', "O'Neil 2Nd"],
    ['=A2&" from "&B2', 'Asha from Pune'], ['=CONCAT(A2:A3)', 'AshaRavi'], ['=CONCATENATE(A2," ",B2)', 'Asha Pune'],
    ['=TEXTJOIN(", ",TRUE,A2:A4)', 'Asha, Ravi, Meena'], ['=TEXTJOIN("-",TRUE,"a","","b")', 'a-b'], ['=TEXTJOIN("-",FALSE,"a","","b")', 'a--b'],
    ['=FIND("-",F3)', 5], ['=SEARCH("E",F4)', 2], ['=SEARCH("m*a",F4)', 1], ['=SUBSTITUTE(F3,"-"," ")', 'ravi 22'],
    ['=SUBSTITUTE("a-b-c","-","+",2)', 'a-b+c'], ['=REPLACE("2026-04",5,1,"/")', '2026/04'], ['=LEFT(F3,FIND("-",F3)-1)', 'ravi'],
    ['=VALUE("1,200")', 1200], ['=EXACT("Pune","pune")', false], ['=REPT("*",3)', '***'], ['=TEXTBEFORE("a@b.com","@")', 'a'],
    ['=TEXTAFTER("a@b.com","@")', 'b.com'], ['=LEFT("Pune")', 'P'], ['=MID("abc",5,2)', ''],
  ])('%s is %s', (f, want) => expect(ev(f)).toEqual(want));
  it('FIND is case-sensitive and gives #VALUE! when missing', () => {
    expect(err('=FIND("m",F4)')).toBe('#VALUE!');
    expect(err('=MID("abc",0,1)')).toBe('#VALUE!');
  });
  it('TEXT formats numbers and dates like Excel', () => {
    expect(ev('=TEXT(1234.5,"#,##0.00")')).toBe('1,234.50');
    expect(ev('=TEXT(0.256,"0%")')).toBe('26%');
    expect(ev('=TEXT(0.2,"0.0%")')).toBe('20.0%');
    expect(ev('=TEXT(42,"000")')).toBe('042');
    expect(ev('=TEXT(1500,"₹#,##0")')).toBe('₹1,500');
    expect(ev('=TEXT(D2,"dd-mm-yyyy")')).toBe('15-01-2024');
    expect(ev('=TEXT(D2,"mmm yyyy")')).toBe('Jan 2024');
    expect(ev('=TEXT(D2,"dddd")')).toBe('Monday');
    expect(ev('=TEXT(D2,"ddd, d mmmm")')).toBe('Mon, 15 January');
  });
});

describe('dates are numbers', () => {
  it('uses Excel serial numbers (1900 system)', () => {
    expect(serial(1900, 1, 1)).toBe(1);
    expect(serial(1900, 3, 1)).toBe(61);
    expect(serial(2026, 4, 15)).toBe(46127);
    expect(fromSerial(60)).toEqual({ y: 1900, m: 2, d: 29 });
    expect(fromSerial(46127)).toEqual({ y: 2026, m: 4, d: 15 });
    expect(ev('=D2')).toBe(45306);
  });
  it.each([
    ['=DATE(2026,4,15)', 46127], ['=DATE(2026,13,1)', 46388], ['=TODAY()', 46127], ['=YEAR(D3)', 2023], ['=MONTH(D4)', 3], ['=DAY(D6)', 28],
    ['=D2+30', 45336], ['=TODAY()-D2', 821], ['=DATEDIF(D3,TODAY(),"Y")', 2], ['=DATEDIF(D3,TODAY(),"M")', 33], ['=DATEDIF(D3,TODAY(),"YM")', 9],
    ['=DATEDIF(D4,TODAY(),"MD")', 15], ['=DATEDIF(D3,TODAY(),"D")', 1019], ['=EOMONTH(D2,0)', 45322], ['=EOMONTH(D2,1)', 45351],
    ['=EDATE(D4,1)', 44681], ['=WEEKDAY(D2)', 2], ['=WEEKDAY(D2,2)', 1], ['=WEEKDAY(D2,3)', 0], ['=NETWORKDAYS(DATE(2026,4,1),DATE(2026,4,30))', 22],
    ['=DAYS(TODAY(),D2)', 821], ['=DATEVALUE("2026-04-15")', 46127], ['=DATEVALUE("15-Apr-2026")', 46127],
  ])('%s is %s', (f, want) => expect(ev(f)).toBe(want));
  it('DATEDIF with the start after the end is #NUM!', () => expect(err('=DATEDIF(TODAY(),D2,"D")')).toBe('#NUM!'));
});

describe('lookups', () => {
  it.each([
    ['=VLOOKUP("Meena",A2:C6,3,FALSE)', 1500], ['=VLOOKUP("meena",A2:C6,2,FALSE)', 'Pune'], ['=VLOOKUP("M*",A2:C6,3,FALSE)', 1500],
    ['=INDEX(C2:C6,3)', 1500], ['=INDEX(A2:C6,2,2)', 'Delhi'], ['=MATCH("Kiran",A2:A6,0)', 4], ['=INDEX(A2:A6,MATCH(400,C2:C6,0))', 'Kiran'],
    ['=XLOOKUP("Ravi",A2:A6,C2:C6)', 800], ['=XLOOKUP("Zoya",A2:A6,C2:C6,"Not found")', 'Not found'], ['=XLOOKUP("Delhi",B2:B6,A2:A6,,0,-1)', 'Sita'],
    ['=XLOOKUP(1000,C2:C5,A2:A5,,-1)', 'Ravi'], ['=XLOOKUP(1000,C2:C5,A2:A5,,1)', 'Asha'], ['=HLOOKUP("Sales",A1:F3,2,FALSE)', 1200],
    ['=ROW(C4)', 4], ['=COLUMN(C4)', 3], ['=ROWS(A2:C6)', 5], ['=COLUMNS(A2:C6)', 3],
  ])('%s is %s', (f, want) => expect(ev(f)).toEqual(want));
  it('approximate VLOOKUP and MATCH find the last value not above (sorted lists)', () => {
    const s = makeSheet({ rows: [[0, 'F'], [40, 'C'], [60, 'B'], [80, 'A']] });
    expect(ev('=VLOOKUP(72,A1:B4,2)', s)).toBe('B');
    expect(ev('=VLOOKUP(80,A1:B4,2,TRUE)', s)).toBe('A');
    expect(ev('=MATCH(59,A1:A4)', s)).toBe(2);
    expect(evaluateIn(s, '=VLOOKUP(-1,A1:B4,2)').code).toBe('#N/A');
  });
  it('lookup errors', () => {
    expect(err('=VLOOKUP("Zoya",A2:C6,3,FALSE)')).toBe('#N/A');
    expect(err('=VLOOKUP("Asha",A2:C6,4,FALSE)')).toBe('#REF!');
    expect(err('=VLOOKUP("Asha",A2:C6,0,FALSE)')).toBe('#VALUE!');
    expect(err('=INDEX(A2:C6,9,1)')).toBe('#REF!');
  });
});

describe('with conditions', () => {
  it.each([
    ['=COUNTIF(B2:B6,"Pune")', 2], ['=COUNTIF(B2:B6,"pune")', 2], ['=COUNTIF(C2:C6,">=800")', 3], ['=COUNTIF(C2:C6,"<>1200")', 4],
    ['=COUNTIF(B2:B6,"<>Pune")', 3], ['=COUNTIF(A2:A6,"?i*")', 2], ['=COUNTIF(C2:C6,"")', 1], ['=COUNTIF(C2:C6,"<>")', 4],
    ['=COUNTIF(C2:C6,1200)', 1], ['=COUNTIF(D2:D6,">"&DATE(2023,12,31))', 2], ['=SUMIF(B2:B6,"Pune",C2:C6)', 2700], ['=SUMIF(C2:C6,">1000")', 2700],
    ['=COUNTIFS(B2:B6,"Pune",C2:C6,">1300")', 1], ['=SUMIFS(C2:C6,B2:B6,"Delhi",E2:E6,"B")', 800], ['=AVERAGEIF(B2:B6,"Pune",C2:C6)', 1350],
    ['=AVERAGEIFS(C2:C6,E2:E6,"A")', 1350], ['=MAXIFS(C2:C6,B2:B6,"Delhi")', 800], ['=MINIFS(C2:C6,E2:E6,"A")', 1200],
  ])('%s is %s', (f, want) => expect(ev(f)).toBe(want));
  it('AVERAGEIF with nothing matching is #DIV/0!', () => expect(err('=AVERAGEIF(B2:B6,"Goa",C2:C6)')).toBe('#DIV/0!'));
});

describe('dynamic arrays spill', () => {
  it('FILTER, SORT, UNIQUE and SEQUENCE spill into the cells below', () => {
    expect(ev('=FILTER(A2:A6,B2:B6="Pune")')).toEqual([['Asha'], ['Meena']]);
    expect(err('=FILTER(A2:A6,B2:B6="Goa")')).toBe('#CALC!');
    expect(ev('=FILTER(A2:A6,B2:B6="Goa","None")')).toBe('None');
    expect(ev('=SORT(C2:C5,1,-1)')).toEqual([[1500], [1200], [800], [400]]);
    expect(ev('=UNIQUE(B2:B6)')).toEqual([['Pune'], ['Delhi'], ['Chennai']]);
    expect(ev('=SEQUENCE(2,3)')).toEqual([[1, 2, 3], [4, 5, 6]]);
    expect(ev('=SORTBY(A2:A5,C2:C5,-1)')).toEqual([['Meena'], ['Asha'], ['Ravi'], ['Kiran']]);
  });
  it('a spill fills the sheet, and #SPILL! when a cell is in the way', () => {
    const s = sheet();
    s.put('H2', '=UNIQUE(B2:B6)');
    expect([s.value('H2'), s.value('H3'), s.value('H4')]).toEqual(['Pune', 'Delhi', 'Chennai']);
    s.put('I1', '=COUNTA(H2:H4)');
    expect(s.value('I1')).toBe(3);
    expect(s.spillOf('H3')).toBe('H2');
    s.put('H3', 'x');
    expect(s.text('H2')).toBe('#SPILL!');
    s.put('J2', '=C2:C3*2');
    expect([s.value('J2'), s.value('J3')]).toEqual([2400, 1600]);
  });
});

describe('the sheet', () => {
  it('recalculates when an input changes and shows formats', () => {
    const s = makeSheet({ rows: [['Rate', 0.18], ['Price', 1000], ['GST', '=B2*B1']], fmt: { B1: '0%', B2: '₹#,##0', B3: '₹#,##0.00' } });
    expect(s.text('B3')).toBe('₹180.00');
    s.put('B1', 0.05);
    expect(s.value('B3')).toBe(50);
    expect(s.text('B1')).toBe('5%');
  });
  it('stores dates typed as text, keeps text that starts with an apostrophe, shows 0 for an empty result', () => {
    const s = makeSheet({ rows: [['2026-04-15', "'900", '=Z9', '=B1+1']] });
    expect(s.value('A1')).toBe(46127);
    expect(s.text('A1')).toBe('15-04-2026');
    expect(s.value('B1')).toBe('900');
    expect(s.kind('B1')).toBe('t');
    expect(s.value('C1')).toBe(0);
    expect(s.value('D1')).toBe(901);
  });
  it('a circle is #CYCLE!, a formula that cannot be read is #NAME?', () => {
    const s = makeSheet({ rows: [['=B1', '=A1', '=SUM(1,']] });
    expect(s.text('A1')).toBe('#CYCLE!');
    expect(s.text('C1')).toBe('#NAME?');
  });
  it('formats like Excel', () => {
    expect(formatValue(1234567, '#,##0')).toBe('1,234,567');
    expect(formatValue(-1234.5, '#,##0.00')).toBe('-1,234.50');
    expect(formatValue(0.075, '0.0%')).toBe('7.5%');
    expect(formatValue(3.14159, '0.00')).toBe('3.14');
    expect(formatValue(5, '0.0#')).toBe('5.0');
    expect(formatValue(1 / 3)).toBe('0.3333333333');
    expect(formatValue(46127, 'dd mmm yyyy')).toBe('15 Apr 2026');
    expect(formatValue(1500, '"Rs "#,##0')).toBe('Rs 1,500');
  });
});

describe('How Excel works it out', () => {
  it('replaces references, then works out one piece at a time', () => {
    const s = makeSheet({ rows: [['Price', 'Qty', 'Rate'], [900, 2, 0.18]] });
    expect(explain(s, '=A2*B2*$C$2', 'D2')).toEqual(['=A2*B2*$C$2', '=900*2*0.18', '=1800*0.18', '=324']);
    expect(explain(s, '=IF(A2*B2>1000,"Big","Small")', 'D2')).toEqual(['=IF(A2*B2>1000,"Big","Small")', '=IF(900*2>1000,"Big","Small")', '=IF(1800>1000,"Big","Small")', '=IF(TRUE,"Big","Small")', '="Big"']);
    expect(explain(s, '=ROUND(A2/7,1)', 'D2')).toEqual(['=ROUND(A2/7,1)', '=ROUND(900/7,1)', '=ROUND(128.571428571429,1)', '=128.6']);
    expect(explain(s, '=SUM(A2:B2)', 'D2')).toEqual(['=SUM(A2:B2)', '=SUM({900,2})', '=902']);
  });
});

describe('the course functions', () => {
  it('has the functions the 49 lessons need', () => {
    for (const f of ['SUM', 'AVERAGE', 'MIN', 'MAX', 'COUNT', 'COUNTA', 'COUNTBLANK', 'ROUND', 'IF', 'AND', 'OR', 'IFS', 'LEFT', 'RIGHT', 'MID', 'LEN', 'TRIM',
      'UPPER', 'PROPER', 'CONCAT', 'TEXTJOIN', 'FIND', 'SUBSTITUTE', 'TODAY', 'DATEDIF', 'EOMONTH', 'WEEKDAY', 'TEXT', 'VLOOKUP', 'INDEX', 'MATCH',
      'XLOOKUP', 'IFERROR', 'COUNTIF', 'SUMIF', 'COUNTIFS', 'SUMIFS', 'AVERAGEIFS', 'FILTER', 'SORT', 'UNIQUE']) expect(FUNCTION_NAMES).toContain(f);
    expect(FUNCTION_NAMES.length).toBeGreaterThanOrEqual(60);
  });
});

describe('E2 functions (chapters 5 to 8)', () => {
  it('WEEKNUM counts weeks from 1 January (Sunday or Monday start)', () => {
    expect(ev('=WEEKNUM(DATE(2026,1,1))')).toBe(1);
    expect(ev('=WEEKNUM(DATE(2026,1,3))')).toBe(1);
    expect(ev('=WEEKNUM(DATE(2026,1,4))')).toBe(2);
    expect(ev('=WEEKNUM(DATE(2026,1,4),2)')).toBe(1);
    expect(ev('=WEEKNUM(DATE(2026,1,5),2)')).toBe(2);
    expect(ev('=WEEKNUM(DATE(2026,4,15))')).toBe(16);
    expect(ev('=WEEKNUM(DATE(2026,12,31))')).toBe(53);
    expect(err('=WEEKNUM(DATE(2026,1,1),9)')).toBe('#NUM!');
  });
  it('WORKDAY skips weekends and holidays', () => {
    expect(ev('=WORKDAY(DATE(2026,4,15),5)')).toBe(serial(2026, 4, 22));
    expect(ev('=WORKDAY(DATE(2026,4,17),1)')).toBe(serial(2026, 4, 20));
    expect(ev('=WORKDAY(DATE(2026,4,20),-1)')).toBe(serial(2026, 4, 17));
    expect(ev('=WORKDAY(DATE(2026,4,15),5,DATE(2026,4,20))')).toBe(serial(2026, 4, 23));
    expect(ev('=WORKDAY(DATE(2026,4,15),0)')).toBe(serial(2026, 4, 15));
  });
  it('XMATCH finds the position, exact by default', () => {
    expect(ev('=XMATCH("Meena",A2:A6)')).toBe(3);
    expect(ev('=XMATCH("meena",A2:A6)')).toBe(3);
    expect(ev('=XMATCH("Delhi",B2:B6,0,-1)')).toBe(5);
    expect(err('=XMATCH("Zara",A2:A6)')).toBe('#N/A');
    expect(ev('=XMATCH(1000,C2:C5,-1)')).toBe(2);
    expect(ev('=XMATCH(1000,C2:C5,1)')).toBe(1);
    expect(ev('=XMATCH("K*",A2:A6,2)')).toBe(4);
    expect(ev('=XMATCH("Grade",A1:F1)')).toBe(5);
  });
  it('SUMIFS and AVERAGEIFS need the sum range the same size as the tested ranges', () => {
    expect(err('=SUMIFS(B2:B6,F2,C2:C6)')).toBe('#VALUE!');
    expect(err('=SUMIFS(C2:C5,B2:B6,"Pune")')).toBe('#VALUE!');
    expect(err('=AVERAGEIFS(C2:C4,B2:B6,"Pune")')).toBe('#VALUE!');
    expect(ev('=SUMIFS(A2:A6,B2:B6,"Pune")')).toBe(0);
  });
  it('TEXTBEFORE and TEXTAFTER count from the right with a minus instance', () => {
    expect(ev('=TEXTAFTER("Sai Kiran Reddy"," ",-1)')).toBe('Reddy');
    expect(ev('=TEXTBEFORE("Sai Kiran Reddy"," ",-1)')).toBe('Sai Kiran');
    expect(ev('=TEXTAFTER("Sai Kiran Reddy"," ",-2)')).toBe('Kiran Reddy');
    expect(ev('=TEXTAFTER("Sai Kiran Reddy"," ",2)')).toBe('Reddy');
    expect(err('=TEXTAFTER("Sai Kiran Reddy"," ",-3)')).toBe('#N/A');
    expect(err('=TEXTAFTER("Sai Kiran Reddy"," ",0)')).toBe('#VALUE!');
    expect(ev('=TEXTBEFORE("a--b--c","--",-1)')).toBe('a--b');
  });
  it('CLEAN, CHAR and CODE', () => {
    expect(ev('=CLEAN("a"&CHAR(10)&"b")')).toBe('ab');
    expect(ev('=LEN("a"&CHAR(10)&"b")')).toBe(3);
    expect(ev('=CHAR(65)')).toBe('A');
    expect(ev('=CODE("apple")')).toBe(97);
    expect(err('=CODE("")')).toBe('#VALUE!');
    expect(err('=CHAR(0)')).toBe('#VALUE!');
  });
});

// E3 (chapter 11, the analyst toolkit): results taken from Excel (Microsoft 365) for the same formulas.
describe('E3: PMT, TAKE and UNIQUE options', () => {
  const s = () => makeSheet({ rows: [['City', 'Sales'], ['Pune', 1200], ['Delhi', 800], ['Pune', 1500], ['Agra', 400]] });
  const e = (f) => { const v = evaluateIn(s(), f, 'H1'); return v?.rows ? v.rows : v; };
  it('PMT gives the payment per period, money out negative', () => {
    expect(e('=PMT(1%,12,10000)')).toBeCloseTo(-888.4878868, 6);
    expect(e('=PMT(8%/12,60,500000)')).toBeCloseTo(-10138.19714, 4);
    expect(e('=PMT(0,10,1000)')).toBe(-100);
    expect(e('=PMT(5%,10,0,10000)')).toBeCloseTo(-795.0457497, 6);
    expect(e('=PMT(1%,12,10000,0,1)')).toBeCloseTo(-879.690977, 6);
    expect(e('=PMT(1%,0,10000)').code).toBe('#NUM!');
    expect(formatValue(e('=-PMT(1%,12,10000)'), '#,##0.00')).toBe('888.49');
  });
  it('TAKE keeps the first or last rows of a block', () => {
    expect(e('=TAKE(SORT(B2:B5,1,-1),2)')).toEqual([[1500], [1200]]);
    expect(e('=TAKE(A2:A5,-1)')).toEqual([['Agra']]);
    expect(e('=TAKE(A2:B5,1,-1)')).toEqual([[1200]]);
    expect(e('=TAKE(A2:A5,0)').code).toBe('#CALC!');
  });
  it('UNIQUE can keep only the items seen once, or compare columns', () => {
    expect(e('=UNIQUE(A2:A5,,TRUE)')).toEqual([['Delhi'], ['Agra']]);
    expect(e('=UNIQUE(A2:A5,FALSE,FALSE)')).toEqual([['Pune'], ['Delhi'], ['Agra']]);
    expect(e('=UNIQUE({1,2,1,3},TRUE)')).toEqual([[1, 2, 3]]);
    expect(e('=UNIQUE({1,1},TRUE,TRUE)').code).toBe('#CALC!');
    expect(e('=ROWS(UNIQUE(A2:A5))')).toBe(3);
    expect(e('=TEXTJOIN(", ",TRUE,SORT(UNIQUE(A2:A5)))')).toBe('Agra, Delhi, Pune');
    expect(FUNCTION_NAMES).toEqual(expect.arrayContaining(['PMT', 'TAKE']));
  });
});

describe('Excel course chapters 12 to 18: tables, names, LET, LAMBDA and the new functions (results from Excel)', () => {
  const T = () => makeSheet({
    rows: [['Item', 'Qty', 'Unit Price'], ['Pen', 2, 10], ['Book', 1, 60], ['Bag', 3, 400]],
    tables: { Sales: 'A1:C4' }, names: { Rate: '$F$1', GST: '=LAMBDA(amt, amt*18%)', Two: '2' }, cells: { F1: 0.1 },
  });
  const at = (s, f, cell = 'H2') => { const v = evaluateIn(s, f, cell); return v?.rows ? v.rows : v?.code ?? v; };
  it('structured references: a column, this row, two columns, the parts, and #REF! for a missing column', () => {
    const s = T();
    expect(at(s, '=SUM(Sales[Qty])')).toBe(6);
    expect(at(s, '=Sales[@[Unit Price]]*Sales[@Qty]', 'D3')).toBe(60);
    expect(at(s, '=[@Qty]', 'D4')).toBe(3);
    expect(at(s, '=Sales[@Qty]', 'D9')).toBe('#VALUE!');
    expect(at(s, '=SUM(Sales[[Qty]:[Unit Price]])')).toBe(476);
    expect(at(s, '=ROWS(Sales[#All])')).toBe(4);
    expect(at(s, '=COUNTA(Sales[#Headers])')).toBe(3);
    expect(at(s, '=SUM(Sales)')).toBe(476);
    expect(at(s, '=SUM(sales[qty])')).toBe(6); // names are not case-sensitive
    expect(at(s, '=SUM(Sales[Price])')).toBe('#REF!');
    expect(tokenize('=Sales[@[Unit Price]]*2')[0]).toMatchObject({ t: 'sref', table: 'SALES', spec: { col: 'UNIT PRICE', at: true } });
    expect(shiftFormula('=Sales[@Qty]*B2', 1, 0)).toBe('=Sales[@Qty]*B3'); // a table reference never moves
  });
  it('a bare [@Col] reads the table the cell sits in when two tables share the row', () => {
    const s = makeSheet({
      rows: [['Bill', 'Amount', null, 'Shop', 'Amount', 'Twice'], ['B-1', 450, null, 'Guntur', 2500], ['B-2', 1200, null, 'Warangal', 5000]],
      tables: { Bills: 'A1:B3', Targets: 'D1:F3' },
    });
    expect(at(s, '=[@Amount]*2', 'F2')).toBe(5000); // Targets, not Bills (450), as in Excel
    expect(at(s, '=[@Amount]', 'B3')).toBe(1200);
    expect(at(s, '=[@Amount]', 'C2')).toBe(450); // in no table: the first table on the row, as before
  });
  it('a table grows when a row is typed under it', () => {
    const s = T();
    s.put('A5', 'Cap'); s.put('B5', 4);
    expect(at(s, '=SUM(Sales[Qty])')).toBe(10);
  });
  it('names from the Name Manager: a range, a constant and a LAMBDA', () => {
    const s = T();
    expect(at(s, '=Rate*1000')).toBe(100);
    expect(at(s, '=Two*Two')).toBe(4);
    expect(at(s, '=GST(500)')).toBe(90);
    expect(at(s, '=Nope')).toBe('#NAME?');
    expect(at(s, '=Nope(2)')).toBe('#NAME?');
  });
  it('LET names a value once; later names may use earlier ones', () => {
    expect(ev('=LET(x,5,SUM(x,1))')).toBe(6);
    expect(ev('=LET(total,SUM(C2:C4),total/COUNT(C2:C4))')).toBeCloseTo(3500 / 3);
    expect(ev('=LET(a,2,b,a*3,b+a)')).toBe(8);
    expect(err('=LET(x,1)')).toBe('#VALUE!');
    expect(err('=LET(1,2,3)')).toBe('#NAME?');
  });
  it('LAMBDA: called in place, through LET, uncalled is #CALC!', () => {
    expect(ev('=LAMBDA(x,y,x+y)(1,2)')).toBe(3);
    expect(ev('=LET(sq,LAMBDA(n,n*n),sq(4)+sq(3))')).toBe(25);
    expect(err('=LAMBDA(x,x*2)')).toBe('#CALC!');
    expect(err('=LAMBDA(x,x*2)(1,2)')).toBe('#VALUE!');
    expect(print(parse('=LAMBDA(x,x*2)(A2)'))).toBe('LAMBDA(X,X*2)(A2)');
  });
  it('PERCENTILE and QUARTILE (inclusive), NPV, IRR and FORECAST.LINEAR as Excel gives them', () => {
    expect(ev('=PERCENTILE({1,2,3,4},0.3)')).toBeCloseTo(1.9, 12);
    expect(ev('=PERCENTILE.INC({1,2,3,4},1)')).toBe(4);
    expect(err('=PERCENTILE({1,2,3,4},1.5)')).toBe('#NUM!');
    expect(ev('=QUARTILE({1,2,4,7,8,9,10,12},1)')).toBeCloseTo(3.5, 12);
    expect(ev('=QUARTILE.INC({1,2,4,7,8,9,10,12},2)')).toBeCloseTo(7.5, 12);
    expect(ev('=NPV(10%,-10000,3000,4200,6800)')).toBeCloseTo(1188.4434123352, 8);
    expect(ev('=NPV(8%,{8000,9200,10000,12000,14500})-40000')).toBeCloseTo(1922.0615549, 6);
    expect(ev('=IRR({-70000,12000,15000,18000,21000,26000})')).toBeCloseTo(0.0866309480, 9);
    expect(ev('=IRR({-70000,12000,15000,18000,21000})')).toBeCloseTo(-0.0212448483, 9);
    expect(ev('=IRR({-70000,12000,15000},-10%)')).toBeCloseTo(-0.4435069413, 9);
    expect(err('=IRR({100,200})')).toBe('#NUM!');
    expect(ev('=FORECAST.LINEAR(30,{6,7,9,15,21},{20,28,31,38,40})')).toBeCloseTo(10.607253, 6);
    expect(ev('=FORECAST(30,{6,7,9,15,21},{20,28,31,38,40})')).toBeCloseTo(10.607253, 6);
    expect(FUNCTION_NAMES).toEqual(expect.arrayContaining(['LET', 'LAMBDA', 'PERCENTILE.INC', 'QUARTILE.INC', 'NPV', 'IRR', 'FORECAST.LINEAR']));
  });
});
