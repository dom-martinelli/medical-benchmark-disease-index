/* Read-only question-level comparisons. Data packets are independently loadable from Pages or disk. */
(function () {
  'use strict';
  const pending=new Map(), cache=new Map();
  let manifestCallback;
  window.medicalAnswerManifest=key=>manifestCallback?.(key);
  window.medicalAnswerPacket=async (key,b64)=>{
    const task=pending.get(key);
    if(!task)return;
    try{
      const bytes=Uint8Array.from(atob(b64),ch=>ch.charCodeAt(0));
      const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      const value=await new Response(stream).json();
      cache.set(key,value);
      if(cache.size>10)cache.delete(cache.keys().next().value);
      task.resolve(value);
    }catch(error){task.reject(error);}
    finally{pending.delete(key);}
  };
  function loadScript(src,failed){
    const script=document.createElement('script');script.src=src;
    script.onload=()=>script.remove();
    script.onerror=()=>{script.remove();failed(new Error('Could not load '+src));};
    document.head.append(script);
  }
  function packet(base,key){
    if(cache.has(key))return Promise.resolve(cache.get(key));
    if(pending.has(key))return pending.get(key).promise;
    let resolve,reject;
    const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});
    pending.set(key,{promise,resolve,reject});
    loadScript(base+key+'.js',e=>{pending.delete(key);reject(e);});return promise;
  }
  function manifest(base){
    return new Promise((yes,no)=>{
      manifestCallback=key=>yes(packet(base,key));
      loadScript(base+'manifest.js?v=20261203-closed-ended',no);
    });
  }
  const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
  const option=(text,value)=>new Option(text,String(value));
  const $=(root,sel)=>root.querySelector(sel);
  const normal=v=>String(v||'').normalize('NFKC').trim().toLocaleLowerCase();
  const asCode=v=>String(v||'').toUpperCase().replace(/[.\s]/g,'');
  const fmt=(v,b)=>v===null||v===undefined?'—':(['percent','preference','rubric'].includes(b.unit)?(v*100).toFixed(2)+'%':Number(v).toFixed(b.unit==='points'?2:3));
  const human=n=>n.toLocaleString('en-US');
  const labelText=lab=>lab[0]+' · '+lab[1]+' ('+lab[2]+')';
  function asText(v){
    if(v===null||v===undefined||v==='')return '';
    if(typeof v==='string'){
      if(/^\s*[\[{"].*[\]}" ]\s*$/s.test(v))try{return asText(JSON.parse(v));}catch{}
      return v;
    }
    if(Array.isArray(v)){
      if(v.every(x=>x&&typeof x==='object'&&'role' in x))return v.map(x=>String(x.role)+' — '+asText(x.content)).join('\n\n');
      return v.map(x=>typeof x==='object'?JSON.stringify(x,null,2):String(x)).join('\n');
    }
    if(typeof v==='object')return Object.entries(v).map(([k,x])=>k+' · '+asText(x)).join('\n');
    return String(v);
  }
  function displayOptions(value){
    if(!value)return '';
    let x=value;
    if(typeof x==='string')try{x=JSON.parse(x);}catch{return x;}
    if(Array.isArray(x))return x.map((v,i)=>(i<26?String.fromCharCode(65+i):String(i+1))+' · '+asText(v)).join('\n');
    return asText(x);
  }
  function sourceLink(url,title){
    if(!/^https?:\/\//i.test(url||''))return el('span','',title);
    const a=el('a','',title);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;
  }
  const presets=[['All specialties',''],['Cardiology · circulatory (I)','I'],['Endocrinology & metabolism (E)','E'],
    ['Neurology · nervous system (G)','G'],['Pulmonology · respiratory (J)','J'],['Gastroenterology · digestive (K)','K'],
    ['Dermatology · skin (L)','L'],['Psychiatry · mental disorders (F)','F'],['Oncology · malignant neoplasms (C)','C'],
    ['Infectious diseases (A, B)','A,B'],['Hematology & immune disorders (D5–D8)','D5,D6,D7,D8'],
    ['Musculoskeletal & connective tissue (M)','M'],['Genitourinary conditions (N)','N'],
    ['Ophthalmology · eye and adnexa (H0–H5)','H0,H1,H2,H3,H4,H5'],['Otology · ear and mastoid (H6–H9)','H6,H7,H8,H9'],
    ['Obstetrics (O)','O'],['Perinatal conditions (P)','P'],['Congenital conditions (Q)','Q'],['Injuries & poisoning (S, T)','S,T']];
  const roleOptions=[['Tested condition','tested'],['Any indexed role',''],['Clinical context','context'],['Ruled-out diagnosis','ruled_out'],['Incorrect option','wrong_option'],['Case diagnosis','case_diagnosis']];
  const markup=`
    <h2>Compare recorded answers</h2><p class="cmp-intro">Choose a leaderboard or filter by disease first. Model columns follow the full leaderboard’s ranks.</p>
    <div class="cmp-fields">
      <label>Specialty by ICD prefix<select data-k="specialty"></select></label>
      <label>Disease or ICD prefixes<input data-k="disease" type="search" placeholder="e.g. E11, E13 or type 2 diabetes"></label>
      <label>Condition role for disease filters<select data-k="role"></select></label>
      <label>ICD chapter<select data-k="chapter"></select></label>
      <label>Publisher specialty<select data-k="native"></select></label>
      <label>Evaluation release<select data-k="release"></select></label>
      <label class="cmp-board-field">Leaderboard and protocol<select data-k="board"></select></label>
      <div><button type="button" data-k="clear">Clear filters</button></div>
    </div>
    <div class="cmp-strip"><span data-k="scope" class="cmp-note"></span><button type="button" data-k="unscope" hidden>Remove content selection</button></div>
    <p data-k="status" class="cmp-status" role="status" aria-live="polite">Loading recorded results…</p>
    <div data-k="result" hidden>
      <div class="cmp-strip"><span data-k="metric"></span><label data-k="ties-wrap" hidden><input type="checkbox" data-k="ties"> <span data-k="ties-text"></span></label></div>
      <details class="cmp-details" data-k="performance"><summary>Model performance on selected questions</summary>
        <p class="cmp-note" data-k="basis"></p><div class="cmp-table-scroll" data-k="means"></div>
        <button type="button" data-k="csv">Download these model scores</button>
      </details>
      <section class="cmp-item"><h3>Question and model answers</h3>
        <div class="cmp-nav"><label>Find a question<input type="search" data-k="find" placeholder="Item ID or question preview"></label>
          <label class="cmp-pick">Question in this slice<select data-k="item"></select></label>
          <button type="button" data-k="prev" aria-label="Previous question">← Previous</button><button type="button" data-k="next" aria-label="Next question">Next →</button></div>
        <div data-k="question" aria-live="polite"></div><div data-k="answers"></div>
      </section><details class="cmp-details"><summary>Scoring and data sources</summary><div data-k="method"></div></details>
    </div>`;
  function mount(root,base,initial={}){
    if(root.medicalComparison)return root.medicalComparison;
    root.classList.add('cmp');root.innerHTML=markup;
    const c=Object.fromEntries(Array.from(root.querySelectorAll('[data-k]'),n=>[n.dataset.k,n]));
    let cat,board,detail,boardTicket=0,questionTicket=0,matching=[],itemList=[],idx=-1,scope=null,scopeName='',summary=[];
    let wantedBoard=initial.board||'',wantedItem=initial.item||'',preferred=initial.board||'';
    const startParams=new URLSearchParams(location.search);
    const updateLink=()=>{
      if(!cat||root.closest('[hidden]'))return;
      const u=new URL(location.href);
      u.searchParams.set('view',initial.view||'evidence');
      if(board)u.searchParams.set('board',board.id);else u.searchParams.delete('board');
      for(const [key,val] of [['icd',c.disease.value],['specialty',c.specialty.value],['conditionRole',c.role.value==='tested'?'':c.role.value||'any'],['chapterFilter',c.chapter.value],['publisherSpecialty',c.native.value],['editionRelease',c.release.value],['nativeItem',idx>=0&&detail?detail.rows[idx][0]:'']]){
        if(val)u.searchParams.set(key,val);else u.searchParams.delete(key);
      }
      if(initial.view==='items')u.hash='';
      try{history.replaceState(history.state,'',u);}catch{}
    };
    function fieldOptions(select,values){select.replaceChildren(...values.map(x=>option(x[0],x[1])));}
    function dropScopeLink(){
      const u=new URL(location.href);u.searchParams.delete('scopeItem');u.searchParams.delete('contentSlice');
      try{history.replaceState(history.state,'',u);}catch{}
    }
    function resetFilters(){
      for(const k of ['specialty','disease','chapter','native','release','find'])c[k].value='';
      c.role.value='tested';scope=null;scopeName='';wantedItem='';wantedBoard='';preferred='';c.ties.checked=false;
    }
    function eligible(){
      const terms=c.disease.value.split(',').map(normal).filter(Boolean);
      const prefixes=c.specialty.value.split(',').filter(Boolean),chapter=c.chapter.value,native=c.native.value;
      const disease=Boolean(terms.length||prefixes.length||chapter);
      const active=Boolean(disease||scope||native);
      if(!active)return {active,accept:()=>true};
      const good=new Set();
      cat.labels.forEach((lab,i)=>{
        const [code,name,role,ch,category]=lab;
        if(disease&&c.role.value&&c.role.value!==role)return;
        if(chapter&&chapter!==ch)return;
        if(prefixes.length&&!prefixes.some(p=>asCode(code).startsWith(p)))return;
        if(terms.length&&!terms.some(t=>/^[a-z](?:\d[\da-z.]*)?$/i.test(t)?asCode(code).startsWith(asCode(t)):normal(name+' '+category).includes(t)))return;
        good.add(i);
      });
      const ids=new Set();
      for(const [q,row] of Object.entries(cat.registry)){
        if(scope&&!scope.has(row[0]))continue;
        if(native&&row[2]!==native)continue;
        if(disease&&!row[1].some(l=>good.has(l)))continue;
        ids.add(Number(q));
      }
      return {active,accept:q=>ids.has(q)};
    }
    function fail(error){
      c.status.className='cmp-status cmp-alert';c.status.textContent='The comparison data could not be loaded. '+(location.protocol==='file:'?'Keep the compare-data folder beside this HTML file. ':'');
      const retry=el('button','','Retry');retry.onclick=()=>cat?filterBoards():start();c.status.append(' ',retry);
      c.result.hidden=true;
    }
    function filterBoards(){
      if(!cat)return;
      const {active,accept}=eligible();
      const choices=cat.boards.map(b=>[b,active?b.items.reduce((n,q)=>n+Number(accept(q)),0):b.items.length])
        .filter(([b,n])=>n>0&&(!c.release.value||c.release.value===b.source));
      choices.sort((a,b)=>a[0].release.localeCompare(b[0].release)||a[0].benchmark.localeCompare(b[0].benchmark)||a[0].protocol.localeCompare(b[0].protocol));
      const best=wantedBoard||preferred||board?.id;
      const selected=choices.find(([b])=>b.id===best)||choices.find(([b])=>b.source==='medhelm'&&b.benchmark==='MedQA'&&b.protocol.endsWith('/ test'))||choices[0];
      fieldOptions(c.board,choices.map(([b,n])=>[b.release+' · '+b.benchmark+' · '+b.protocol+' ('+human(n)+')',b.id]));
      c.unscope.hidden=!scope;c.scope.textContent=scope?'Content selection · '+scopeName:'';
      c.status.className='cmp-status';
      if(!selected){boardTicket++;questionTicket++;board=null;detail=null;idx=-1;c.result.hidden=true;c.status.textContent='No leaderboards have recorded questions matching these filters.';updateLink();return;}
      board=selected[0];c.board.value=board.id;
      matching=board.items.map((q,i)=>accept(q)?i:-1).filter(i=>i>=0);
      const coded=board.items.filter(q=>cat.registry[q]?.[1].length).length;
      c.status.textContent=human(choices.length)+' of '+human(cat.boards.length)+' leaderboards · '+human(matching.length)+' matching question'+(matching.length===1?'':'s')+'. This protocol has ICD labels on '+human(coded)+' of '+human(board.items.length)+' questions.';
      c.performance.open=active;
      loadBoard(board);
    }
    async function loadBoard(b){
      const ticket=++boardTicket;++questionTicket;detail=null;idx=-1;c.result.hidden=true;
      try{
        const d=await packet(base,b.packet);if(ticket!==boardTicket)return;
        detail=d;c.result.hidden=false;
        const extra=b.models.length-10;c['ties-wrap'].hidden=extra<=0;c['ties-text'].textContent='Include '+Math.max(0,extra)+' tied at the cutoff';
        c.metric.textContent=b.metric.replaceAll('_',' ')+(b.unit==='points'?' / '+b.scale:'')+(b.higher?'':' · lower is better')+' · '+human(b.ranked)+' ranked systems';
        c.method.replaceChildren(el('p','',b.method),sourceLink(b.url,'Original evaluation release ↗'));
        if(b.license)c.method.append(' · ',sourceLink(b.license[1],b.license[0]));
        c.method.append(el('p','cmp-note','Conditions are named from the question text and coded by searching the official ICD-10-CM April 1, 2026 code set; a code that is not in the code set is left blank. An additional comparison rule matches a diagnosis question’s keyed answer to an exact code description. Specialty presets select the ICD prefixes in their names. Publisher specialties use the source’s own tags. The existing disease labels have no independent human validation in this release.'),sourceLink(new URL('comparison-data.md',location.href).href,'Data coverage, scoring and access ↗'));
        renderMeans();listQuestions();
      }catch(e){if(ticket===boardTicket)fail(e);}
    }
    const shownModels=()=>board.models.slice(0,c.ties.checked?undefined:10);
    function renderMeans(){
      const pair=board.unit==='preference', models=shownModels(),shared=matching.filter(i=>detail.rows[i][1]);
      summary=models.map((m,j)=>{
        let sum=0,n=0,questions=0;
        for(const i of pair?matching:shared){const row=detail.rows[i],v=row[2][j];if(v===null)continue;
          const weight=pair?row[3][j]:1;if(weight){sum+=v*weight;n+=weight;questions++;}}
        return {m,j,value:n?sum/n:null,n,questions};
      });
      c.basis.textContent=pair?'Each model’s mean weights its released pairwise judgments. The models can have different opponents and judgment counts.':
        human(shared.length)+' shared scored question'+(shared.length===1?'':'s')+' in this selection. Repeated attempts are averaged within each question, then each question receives equal weight.';
      const t=el('table'),head=t.createTHead().insertRow(),body=t.createTBody();
      const headers=['Overall rank','Model or system','Overall score','Selected score','Scored questions',...(pair?['Judgments']:[])];
      for(const h of headers){const cell=el('th','',h);cell.scope='col';head.append(cell);}
      for(const s of summary){const r=body.insertRow();[s.m[1],s.m[0],fmt(s.m[2],board),fmt(s.value,board),human(s.questions),...(pair?[human(s.n)]:[])].forEach((v,i)=>{const td=r.insertCell();td.textContent=v;if(i!==1)td.className='cmp-numeric';});}
      c.means.replaceChildren(t);
    }
    function listQuestions(){
      if(!detail)return;
      const t=normal(c.find.value);
      itemList=matching.filter(i=>!t||normal(detail.rows[i][0]+' '+(detail.previews?.[i]||'')).includes(t));
      const selected=itemList.find(i=>detail.rows[i][0]===wantedItem)||0;
      const retained=wantedItem&&itemList.includes(selected)&&detail.rows[selected][0]===wantedItem?selected:(itemList.includes(idx)?idx:itemList[0]);
      idx=retained??-1;
      const opts=document.createDocumentFragment();
      // Show every matching question; the option labels contain the native ID when text is unavailable.
      itemList.forEach((i,k)=>opts.append(option((k+1)+' / '+itemList.length+' · '+(detail.previews?.[i]||detail.rows[i][0]),i)));
      c.item.replaceChildren(opts);c.item.value=String(idx);wantedItem='';
      showQuestion();
    }
    function scoredText(row){return row[3]===null?'No recorded score':fmt(row[3],board);}
    function attemptDetails(r,urls,k){
      const d=el('details','cmp-attempt');d.append(el('summary','','Attempt '+(k+1)+' · '+scoredText(r)));
      d.append(el('p','cmp-thin','Source attempt '+r[0]));
      if(r[1])d.append(el('p','cmp-record',asText(r[1])));
      if(r[2]&&r[2]!==r[1])d.append(el('p','cmp-record','Parsed prediction · '+asText(r[2])));
      if(r[5]!==null)d.append(sourceLink(urls[r[5]],'Source record ↗'),' ');
      d.append(el('span','cmp-thin',String(r[6]??'')));return d;
    }
    function answerTable(records,urls,row){
      const models=shownModels(),t=el('table','cmp-answer-grid'),head=t.createTHead().insertRow(),body=t.createTBody();
      head.append(el('th','cmp-row-label','Model'));
      models.forEach(m=>{const th=el('th');th.scope='col';th.append(el('span','cmp-rank','Rank '+m[1]),document.createTextNode(m[0]));head.append(th);});
      const lines=['Item score','Recorded answer','Attempts & source'].map(label=>{const tr=body.insertRow(),th=el('th','cmp-row-label',label);th.scope='row';tr.append(th);return tr;});
      models.forEach((m,j)=>{
        const arr=records[j]||[];
        const rep=arr.find(r=>r[3]!==null&&r[1])||arr.find(r=>r[3]!==null&&r[2])||arr.find(r=>r[1]||r[2])||arr[0];
        const s=lines[0].insertCell(),ng=arr.filter(r=>r[3]!==null).length;
        const value=row[2][j],binary=ng===1&&(value===0||value===1)&&/accuracy|exact[ _-]match|correctness/i.test(board.metric);
        s.append(el('span','cmp-score',binary?(value===1?'Correct · 1':'Incorrect · 0'):fmt(value,board)));
        if(ng>1)s.append(el('div','cmp-thin','Mean of '+human(ng)+(board.unit==='preference'?' judgments':' scored attempts')));
        const out=lines[1].insertCell(),traces=lines[2].insertCell();
        if(!rep){out.textContent='No recorded attempt';traces.textContent='—';return;}
        if(rep[1])out.append(el('div','cmp-record',asText(rep[1])));
        else out.append(el('span','cmp-thin',rep[4]==='source_only'?'Full response at the source':rep[4]==='redacted'?'Response redacted':'Response unavailable'));
        if(rep[4]==='choice_only')out.append(el('div','cmp-thin','Recorded choice'));
        if(rep[2]&&rep[2]!==rep[1])out.append(el('div','cmp-record','Parsed prediction · '+asText(rep[2])));
        if(arr.length>1)out.append(el('div','cmp-thin','Attempt '+(arr.indexOf(rep)+1)+' of '+arr.length+' · '+scoredText(rep)));
        arr.forEach((r,k)=>traces.append(attemptDetails(r,urls,k)));
      });
      const wrap=el('div','cmp-table-scroll');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label','Recorded model answers, scroll horizontally for more models');wrap.append(t);return wrap;
    }
    async function showQuestion(){
      const ticket=++questionTicket,at=itemList.indexOf(idx);
      c.prev.disabled=at<=0;c.next.disabled=at<0||at>=itemList.length-1;c.item.value=String(idx);
      c.answers.replaceChildren();c.question.replaceChildren();
      if(!detail||idx<0){c.question.append(el('p','cmp-note','No questions match this text or item ID.'));return;}
      updateLink();
      c.question.textContent='Loading question and recorded answers…';
      try{
        const page=await packet(base,detail.pages[Math.floor(idx/detail.pageSize)]);
        if(ticket!==questionTicket)return;
        const [q,opt,ref,url,records,visual]=page.items[idx%detail.pageSize],row=detail.rows[idx];
        const reg=cat.registry[board.items[idx]],box=el('div','cmp-prompt');
        box.append(el('div','cmp-meta','Item '+row[0]+(reg?.[0]?' · Index '+reg[0]:'')+(board.unit==='preference'?' · Pairwise judgments':(row[1]?' · Shared scoring cohort':' · Outside the shared scoring cohort'))));
        if(reg?.[0]){
          const indexed=new URL(location.href);indexed.search="";indexed.hash="";indexed.searchParams.set("item",reg[0]);
          indexed.searchParams.set("view","content");indexed.searchParams.set("expand","question");
          box.append(sourceLink(indexed.href,"Open this item in the disease index"));
        }
        if(board.source==="healthbench")box.append(sourceLink(new URL("../#healthbench",location.href).href,"HealthBench ID resolver"));
        const missingText = board.text_policy === 'withhold' ? 'Question text not licensed for display.' : 'Question text is unavailable in this edition.';
        box.append(el('div','cmp-question',q?asText(q):missingText));
        if(reg?.[1]?.length){
          const labs=reg[1].map(i=>cat.labels[i]);box.append(el('p','cmp-labels',labs.map(labelText).join(' · ')));
          const p=el('details','cmp-reference');p.append(el('summary','','ICD label provenance'));
          labs.forEach(l=>p.append(el('div','cmp-thin',l[0]+' · '+l[3]+' · '+l[5])));box.append(p);
        }else box.append(el('p','cmp-note','This question has no indexed ICD code.'));
        if(visual)box.append(el('p','cmp-thin','Image reference · '+visual+' (see original question source)'));
        if(reg?.[2])box.append(el('p','cmp-labels','Publisher specialty · '+reg[2]));
        if(opt||ref){const d=el('details','cmp-reference');d.append(el('summary','','Answer options and reference'));
          if(opt)d.append(el('pre','',displayOptions(opt)));if(ref)d.append(el('pre','','Reference · '+asText(ref)));box.append(d);}
        if(url!==null)box.append(sourceLink(page.u[url],'Question source ↗'));
        c.question.replaceChildren(box);c.answers.replaceChildren(answerTable(records,page.u,row));
      }catch(e){if(ticket===questionTicket){c.question.textContent='The recorded answers for this question could not be loaded. ';const retry=el('button','','Retry question');retry.onclick=showQuestion;c.question.append(retry);}}
    }
    function chooseBoard(id,item='',clear=false){
      if(clear&&cat){resetFilters();}
      wantedBoard=id||'';preferred=id||'';wantedItem=item||'';c.find.value='';
      if(cat)filterBoards();
    }
    function applyScope(ids,title,keepFilters=false){
      if(!keepFilters)resetFilters();
      scope=new Set(ids);scopeName=title||human(scope.size)+' indexed items';filterBoards();
    }
    function delay(fn){let timer;return()=>{clearTimeout(timer);timer=setTimeout(fn,140);};}
    function exportMeans(){
      const rows=[['leaderboard_id','release','benchmark','protocol','metric','unit','model','overall_rank','overall_score','selected_score','question_count','judgment_count','ICD_or_condition','specialty_prefixes','chapter','role','publisher_specialty','content_selection']];
      for(const s of summary)rows.push([board.id,board.release,board.benchmark,board.protocol,board.metric,board.unit,s.m[0],s.m[1],s.m[2],s.value??'',s.questions,board.unit==='preference'?s.n:'',c.disease.value,c.specialty.value,c.chapter.value,c.role.value,c.native.value,scope?scopeName:'']);
      const csv=rows.map(r=>r.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n');
      const a=el('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));a.download=board.id+'-selected-scores.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
    }
    for(const field of [c.disease])field.oninput=delay(()=>{wantedBoard='';c.find.value='';filterBoards();});
    for(const field of [c.chapter,c.role,c.specialty,c.native,c.release])field.onchange=()=>{wantedBoard='';c.find.value='';filterBoards();};
    c.board.onchange=()=>chooseBoard(c.board.value);
    c.find.oninput=delay(listQuestions);c.item.onchange=()=>{idx=Number(c.item.value);showQuestion();};
    for(const [button,d] of [[c.prev,-1],[c.next,1]])button.onclick=()=>{const n=itemList.indexOf(idx)+d;if(n>=0&&n<itemList.length){idx=itemList[n];showQuestion();}};
    c.clear.onclick=()=>{dropScopeLink();resetFilters();filterBoards();};c.unscope.onclick=()=>{dropScopeLink();scope=null;scopeName='';filterBoards();};
    c.ties.onchange=()=>{if(detail){renderMeans();showQuestion();}};c.csv.onclick=exportMeans;
    async function start(){
      c.status.textContent='Loading recorded results…';
      try{
        cat=await manifest(base);
        fieldOptions(c.specialty,presets);fieldOptions(c.role,roleOptions);
        const roman='I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII'.split(' ');
        const chapters=[...new Set(cat.labels.map(l=>l[3]))].sort((a,b)=>roman.indexOf(a.split('.')[0])-roman.indexOf(b.split('.')[0])), natives=[...new Set(Object.values(cat.registry).map(r=>r[2]).filter(Boolean))].sort();
        fieldOptions(c.chapter,[['All chapters',''],...chapters.map(x=>[x,x])]);fieldOptions(c.native,[['All publisher specialties',''],...natives.map(x=>[x,x])]);
        const releases=[...new Map(cat.boards.map(b=>[b.source,b.release]))].sort((a,b)=>a[1].localeCompare(b[1]));
        fieldOptions(c.release,[['All releases',''],...releases.map(([id,label])=>[label,id])]);
        for(const [key,param] of [['disease','icd'],['chapter','chapterFilter'],['native','publisherSpecialty'],['specialty','specialty'],['release','editionRelease']]){
          if(startParams.has(param))c[key].value=startParams.get(param);
        }
        if(startParams.has('conditionRole'))c.role.value=startParams.get('conditionRole')==='any'?'':startParams.get('conditionRole');
        filterBoards();
      }catch(e){fail(e);}
    }
    const control={chooseBoard,applyScope,refreshLink:updateLink,ready:start()};root.medicalComparison=control;return control;
  }
  window.MedicalAnswerBrowser={mount};
})();
