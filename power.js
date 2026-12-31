for(const board of document.querySelectorAll('.board')){
  const select=board.querySelector('select'), input=board.querySelector('input');
  const body=board.querySelector('tbody'), rows=Array.from(body.rows);
  const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
  function update(){
    const key=select.value, filter=norm(input.value);
    const rank=r=>Number(r.querySelector('[data-field="'+key+'"]').dataset.rank)||Infinity;
    const ordered=rows.slice().sort((a,b)=>rank(a)-rank(b)||a.cells[1].textContent.localeCompare(b.cells[1].textContent));
    let count=0;
    for(const row of ordered){
      row.hidden=!norm(row.cells[1].textContent).includes(filter);
      if(!row.hidden)count++;
      row.cells[0].textContent=isFinite(rank(row))?rank(row):'—';
      body.appendChild(row);
    }
    for(const cell of board.querySelectorAll('[data-field]'))cell.classList.toggle('active',cell.dataset.field===key);
    const target=board.querySelector('th.active');
    target.parentElement.insertBefore(target,target.parentElement.children[2]);
    for(const row of rows)row.insertBefore(row.querySelector('td.active'),row.cells[2]);
    board.querySelector('.scroll').scrollLeft=0;
    board.querySelector('output').textContent=count+' / '+rows.length;
  }
  board.querySelector('.filters').hidden=false;
  select.onchange=update;input.oninput=update;update();
}
