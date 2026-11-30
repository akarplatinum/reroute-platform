export const moneyDefaults={sale:100,wholesale:60,marketplace:15,fulfillment:8,operations:5,agency:8};
export function calculateMoney(input){
 const values={};
 for(const key of Object.keys(moneyDefaults)){
  const raw=input[key];if(raw===undefined||raw===null||String(raw).trim()==='')throw Error('Enter a value for '+key+'.');
  const n=Number(raw);if(!Number.isFinite(n)||n<0||n>1e9)throw Error('Use a non-negative amount for '+key+'.');values[key]=n;
 }
 if(values.sale===0)throw Error('Customer sale price must be greater than zero.');
 const costs=values.marketplace+values.fulfillment+values.operations,direct=values.sale-costs;
 return {...values,costs,direct,resellerRemainder:direct-values.wholesale,agencyNet:direct-values.agency,increment:direct-values.wholesale,upliftPercent:values.wholesale>0?(direct-values.wholesale)/values.wholesale*100:null};
}
export function waterfallRows(m,mode='direct'){
 if(mode==='wholesale')return [{id:'wholesale',label:['Wholesale proceeds','to the brand'],amount:m.wholesale,start:0,end:m.wholesale,kind:'total'}];
 let balance=m.sale;
 const rows=[{id:'sale',label:['Customer','payment'],amount:m.sale,start:0,end:m.sale,kind:'start'}];
 const costs=[['marketplace',['Marketplace','fees'],m.marketplace],['fulfillment',['Fulfillment /','inbound / storage'],m.fulfillment],['operations',['Returns / ads /','software / operations'],m.operations]];
 if(mode==='reseller')costs.push(['acquisition',['Earlier inventory','purchase'],m.wholesale]);
 if(mode==='agency')costs.push(['agency',['Agency','service fee'],m.agency]);
 for(const [id,label,amount] of costs){const end=balance-amount;rows.push({id,label,amount,start:balance,end,kind:'deduction'});balance=end;}
 rows.push({id:'remaining',label:mode==='reseller'?['Reseller remainder','before overhead/tax']:['Brand net','channel proceeds'],amount:balance,start:0,end:balance,kind:'total'});
 return rows;
}
