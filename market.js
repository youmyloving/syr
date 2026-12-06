'use strict';
const products = new Map(PRODUCTS.map(p => [p.id, p]));
const thresholds = [[1000,15],[700,10],[500,5]];
const pickupPoints = {
  'Пенза': ['Центр', 'Терновка'],
  'Москва': ['Метро «Киевская»']
};
const format = new Intl.NumberFormat('ru-RU',{ maximumFractionDigits:2 });
const money = value => format.format(value / 100) + ' ₽';
const clean = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
function options(p) {
  const rule = VARIANT_RULES[p.id];
  if (rule?.options) return rule.options;
  if (rule?.type === 'weight') {
    const weights = [];
    for (let g = rule.min; g <= rule.max; g += rule.step) weights.push(g + ' г');
    return weights;
  }
  if (p.pricePerKg) return ['200 г','300 г','500 г','1000 г'];
  return p.pricePerL ? ['0.5 л','1 л'] : ['1 шт'];
}
function grams(variant) {
  const m = variant.match(/(?:^|[(\s])[≈~]?\s*(\d+(?:[.,]\d+)?)\s*(кг|г)/i);
  return m ? Number(m[1].replace(',','.')) * (m[2] === 'кг' ? 1000 : 1) : 0;
}
function price(p, variant) {
  if (p.pricePerKg) return p.pricePerKg * grams(variant) / 1000;
  if (p.pricePerL) return p.pricePerL * parseFloat(variant);
  return p.pricePerUnit;
}
function quote(items) {
  const weights = new Map();
  for (const item of items) {
    weights.set(item.id, (weights.get(item.id) || 0) + grams(item.variant) * item.qty);
  }
  let subtotal = 0;
  const lines = items.map(item => {
    const p = products.get(item.id);
    const rate = CHEESE_GROUP_IDS.has(p.group) ? thresholds.find(([g]) => weights.get(p.id) >= g)?.[1] || 0 : 0;
    const base = price(p,item.variant);
    const sum = Math.round(base * item.qty * (100 - rate));
    subtotal += sum;
    return { ...item, name:p.name, group:p.group, base, rate, sum };
  });
  return { lines, subtotal };
}
function shipping(city, method, total) {
  if (method === 'pickup') return 0;
  if (city === 'Москва') return null;
  return total >= 200000 ? 0 : total >= 100000 ? 20000 : 30000;
}
function merge(items, item) {
  const entry = items.find(i => i.id === item.id && i.variant === item.variant);
  if (entry) entry.qty += item.qty;
  else items.push({...item});
}
function restore(items) {
  if (!Array.isArray(items)) return [];
  const result = [];
  for (const i of items) {
    const p = products.get(i?.id);
    if (!p || !Number.isSafeInteger(i.qty) || i.qty < 1 || typeof i.variant !== 'string') continue;
    const variant = i.flavor ? i.variant + ' · вкус: ' + i.flavor : i.variant;
    if (price(p,variant) > 0 && Number.isFinite(price(p,variant))) merge(result,{id:p.id,variant,qty:i.qty});
  }
  return result;
}
const $ = id => document.getElementById(id);
const tg = window.Telegram?.WebApp;
const sheet = $('sheet');
const content = $('content');
const icon = name => '<svg aria-hidden="true"><use href="#' + name + '"/></svg>';
const read = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem('syromania-' + key)) ?? fallback; } catch { return fallback; }
};
function save(key,value) {
  try { localStorage.setItem('syromania-' + key,JSON.stringify(value)); } catch {}
}
const cart = restore(read('cart',read('new-cart',[])));
const favorites = new Set(read('favorites',[]));
const orders = read('sent-orders-v2',[]);
const contact = {city:'Пенза', phone:'', address:'', comment:'', method:'delivery', ...read('checkout',{})};
if (!Object.hasOwn(pickupPoints,contact.city)) contact.city='Пенза';
let group = '';
let saved = false;
let sending = false;
const groups = [{id:'',title:'Все товары'},{id:'cheese',title:'Все сыры'},...GROUPS];
const featured = [
  ['mozzarella','К завтраку','Моцарелла','Для салатов и тостов'],
  ['halloumi-tomato-basil-garlic','На сковороду','Халлуми','С томатом и базиликом'],
  ['rolls-apricot-cedar','К чаю','Сырный рулет','С курагой и кедровым орехом']
];
function showSlide(index) {
  const [id,label,title,detail] = featured[index];
  $('occasion').textContent = label;
  $('heroTitle').textContent = title;
  $('intro').textContent = detail;
  $('heroImg').src = products.get(id).img;
  $('choose').onclick = () => productView(products.get(id));
  [...$('slides').children].forEach((btn,i) => btn.setAttribute('aria-pressed',String(i===index)));
}
function openSheet(title, markup, back) {
  $('caption').textContent = title;
  content.innerHTML = markup;
  $('back').hidden = !back;
  $('back').onclick = back || null;
  if (!sheet.open) sheet.showModal();
  content.scrollTop = 0;
  tg?.BackButton?.show();
}
function goBack() {
  if (sending) return;
  if ($('back').hidden) sheet.close();
  else $('back').click();
}
sheet.oncancel = e => { e.preventDefault(); goBack(); };
sheet.onclose = () => tg?.BackButton?.hide();
$('close').onclick = () => { if (!sending) sheet.close(); };
tg?.ready();
tg?.expand();
tg?.BackButton?.onClick(goBack);
const art = p => '<span class="art ' + p.group + '">' + icon(({dairy:'milk',sweets:'cake',bakery:'bread'})[p.group] || 'cheese') + '</span>';
document.addEventListener('error', event => {
  const img = event.target;
  if (img.dataset?.fallback) img.outerHTML = art(products.get(img.dataset.fallback));
}, true);
function photo(p) {
  return p.img ? `<img alt="" src="${clean(p.img)}" loading="lazy" data-fallback="${p.id}">` : art(p);
}
function stepper(qty, data) {
  return `<div class="step"><button type="button" ${data} data-shift="-1" aria-label="Уменьшить количество">−</button><span>${qty}</span><button type="button" ${data} data-shift="1" aria-label="Увеличить количество">+</button></div>`;
}
function card(p) {
  const variant = options(p)[0];
  const item = cart.find(i => i.id === p.id && i.variant === variant);
  return `<article>
    <button class="photo" data-product="${p.id}" aria-label="Подробнее: ${clean(p.name)}">${photo(p)}</button>
    <button class="fav" data-fav="${p.id}" aria-label="Избранное: ${clean(p.name)}" aria-pressed="${favorites.has(p.id)}">${icon('heart')}</button>
    <div class="price">${money(Math.round(price(p,variant)*100))}</div>
    <h3><button data-product="${p.id}">${clean(p.name)}</button></h3>
    <button class="pack" data-product="${p.id}" aria-label="Выбрать фасовку: ${clean(p.name)}">${clean(variant)}${p.pricePerKg || options(p).length>1 || p.flavors ? ' <span aria-hidden="true">⌄</span>' : ''}</button>
    ${item && !p.flavors ? stepper(item.qty,'data-add="'+p.id+'"') : `<button class="add" data-add="${p.id}" data-shift="1">＋ ${p.flavors ? 'Выбрать вкус' : 'В корзину'}</button>`}
  </article>`;
}
const fold = value => value.toLowerCase().replaceAll('ё','е');
const first = p => price(p,options(p)[0]);
const plural = new Intl.PluralRules('ru');
const sorted = [...PRODUCTS].sort((a,b) => Number(Boolean(b.img && !b.img.startsWith('http'))) - Number(Boolean(a.img && !a.img.startsWith('http'))));
function render() {
  const query = fold($('query').value.trim());
  const list = sorted.filter(p => {
    if (saved && !favorites.has(p.id)) return false;
    if (group === 'cheese' ? !CHEESE_GROUP_IDS.has(p.group) : group && p.group !== group) return false;
    const terms = fold([p.name, GROUPS.find(g => g.id === p.group)?.title,...(p.flavors || [])].join(' '));
    return query.split(/\s+/).every(w => terms.includes(w));
  });
  const order = $('sort').value;
  if (order === 'asc') list.sort((a,b) => first(a)-first(b));
  if (order === 'desc') list.sort((a,b) => first(b)-first(a));
  if (order === 'name') list.sort((a,b) => a.name.localeCompare(b.name,'ru'));
  $('features').hidden = Boolean(saved || group || query);
  $('home').setAttribute('aria-current',saved?'false':'page');
  $('saved').setAttribute('aria-current',saved?'page':'false');
  $('heading').textContent = saved ? 'Избранное' : query ? 'Поиск' : group ? groups.find(g => g.id===group).title : 'Каталог';
  $('count').textContent = list.length + ' ' + ({one:'товар',few:'товара'}[plural.select(list.length)] || 'товаров');
  $('cats').hidden = saved;
  for (const btn of $('cats').children) btn.setAttribute('aria-pressed',String(btn.dataset.group === group));
  $('goods').innerHTML = list.map(card).join('') || `<div class="empty"><h3>${saved && !query ? 'Сохраняйте товары сердечком' : 'Ничего не найдено'}</h3><button class="secondary" data-reset>В каталог</button></div>`;
  const count = cart.reduce((sum,i) => sum+i.qty,0);
  $('badge').hidden = !count;
  $('badge').textContent = count;
  $('amount').textContent = count ? money(quote(cart).subtotal) : 'Корзина';
  $('basket').setAttribute('aria-label',count ? 'Корзина, '+$('amount').textContent : 'Корзина');
}
function commitCart() {
  save('cart',cart);
  render();
}
function browse(id='', onlySaved=false) {
  group=id;
  saved=onlySaved;
  $('query').value='';
  render();
  $('cats').querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest',inline:'nearest'});
  window.scrollTo(0,0);
}
$('cats').innerHTML = groups.map(g => `<button data-group="${g.id}">${g.title}</button>`).join('');
$('cats').onclick = e => { if (e.target.hasAttribute('data-group')) browse(e.target.dataset.group); };
$('home').onclick = () => browse();
$('saved').onclick = () => browse('',true);
$('sort').onchange = render;
$('query').oninput = () => { render(); window.scrollTo(0,0); };
$('city').value = contact.city;
$('city').onchange = () => {
  contact.city = $('city').value;
  contact.address = '';
  contact.point = '';
  save('checkout',contact);
};
$('goods').onclick = event => {
  const btn = event.target.closest('button');
  if (!btn) return;
  const { product, fav, add, shift } = btn.dataset;
  if (btn.hasAttribute('data-reset')) return browse();
  if (product) return productView(products.get(product));
  if (fav) {
    if (favorites.has(fav)) favorites.delete(fav); else favorites.add(fav);
    save('favorites',[...favorites]);
    if (saved) render(); else btn.setAttribute('aria-pressed',String(favorites.has(fav)));
  }
  if (add) {
    const p=products.get(add);
    if (p.flavors) return productView(p);
    const variant=options(p)[0];
    const index=cart.findIndex(i => i.id===add && i.variant===variant);
    if (index<0) cart.push({id:add,variant,qty:1});
    else if ((cart[index].qty+=Number(shift))<=0) cart.splice(index,1);
    commitCart();
  }
};
[...$('slides').children].forEach((btn,i) => btn.onclick = () => showSlide(i));
showSlide(0);
$('rates').onclick = () => {
  openSheet('Скидка за вес','<p>Складываем вес всех порций одного сыра. Скидка применяется автоматически.</p>' +
    thresholds.slice().reverse().map(([g,r]) => '<div class="summary row">От '+g+' г <b>−'+r+'%</b></div>').join('') +
    '<button class="primary" id="cheeses">Выбрать сыр</button>');
  $('cheeses').onclick=()=>{ sheet.close(); browse('cheese'); };
};
function productView(p, index = -1) {
  const editing = index >= 0;
  const original = cart[index];
  const otherItems = cart.filter((_, i) => i !== index);
  const packs = options(p);
  const unit = p.pricePerKg ? money(p.pricePerKg*100)+' / кг' : p.pricePerL ? money(p.pricePerL*100)+' / л' : money(p.pricePerUnit*100);
  const select = list => list.map(v => '<option>'+clean(v)+'</option>').join('');
  openSheet(p.name,`<form id="productForm" class="stack">
    ${p.img ? '<img class="detail" src="'+clean(p.img)+'" alt="" data-fallback="'+p.id+'">' : ''}
    <strong>${unit}</strong><p>${clean(p.description)}</p>
    ${packs.length>6 ? '<label>Фасовка<select name="pack">'+select(packs)+'</select></label>' :
      '<div class="options">'+packs.map((v,i) => '<button type="button" data-pack="'+i+'" aria-pressed="'+(i===0)+'">'+clean(v)+'</button>').join('')+'</div>'}
    ${p.flavors ? '<label>Вкус<select name="flavor">'+select(p.flavors)+'</select></label>' : ''}
    ${p.pricePerKg ? '<label>Свой вес на порцию, г<input name="weight" type="number" min="1" max="5000" step="1" placeholder="По желанию" inputmode="numeric"></label>' : ''}
    <div class="row"><strong>Количество порций</strong>${stepper(1,'data-qty')}</div>
    <p id="saving" class="muted" hidden></p>
    <div class="actions"><button class="primary" id="buy" type="submit"></button></div>
  </form>`, editing ? cartView : null);
  const form=$('productForm');
  const fields=form.elements;
  const [variant, flavor] = (original?.variant || packs[0]).split(' · вкус: ');
  let pack = packs.includes(variant) ? variant : packs[0];
  let qty = original?.qty || 1;
  if (fields.pack) fields.pack.value = pack;
  if (fields.flavor && flavor) fields.flavor.value = flavor;
  if (fields.weight && !packs.includes(variant)) fields.weight.value = grams(variant);
  function selected() {
    let variant=fields.weight?.value ? Number(fields.weight.value)+' г' : fields.pack?.value || pack;
    if (fields.flavor) variant+=' · вкус: '+fields.flavor.value;
    return {id:p.id,variant,qty};
  }
  function update() {
    const item=selected();
    const next=quote([...otherItems,item]);
    const rate=next.lines.at(-1).rate;
    $('buy').disabled=!form.checkValidity();
    const change = next.subtotal - quote(cart).subtotal;
    let label = 'Добавить за ' + money(change);
    if (editing) label = 'Сохранить · корзина ' + money(next.subtotal);
    else if (change <= 0) label = 'Добавить · корзина ' + money(next.subtotal);
    $('buy').textContent = $('buy').disabled ? 'Проверьте вес' : label;
    $('saving').hidden=!rate;
    $('saving').textContent='Учтена скидка '+rate+'% на весь вес этого сыра';
    form.querySelector('.step span').textContent=qty;
    form.querySelectorAll('[data-pack]').forEach(b => b.setAttribute('aria-pressed',String(!fields.weight?.value && pack===packs[Number(b.dataset.pack)])));
  }
  form.oninput=update;
  if (fields.pack) fields.pack.onchange=()=>{ if(fields.weight) fields.weight.value=''; update(); };
  form.onclick=e=>{
    const b=e.target.closest('button');
    if(!b) return;
    if(b.hasAttribute('data-pack')) {
      pack=packs[Number(b.dataset.pack)];
      if(fields.weight) fields.weight.value='';
    }
    if(b.dataset.shift) qty=Math.max(1,qty+Number(b.dataset.shift));
    update();
  };
  form.onsubmit=e=>{
    e.preventDefault();
    const item = selected();
    if (editing) cart.splice(index, 1);
    const duplicate = cart.find(i => i.id === item.id && i.variant === item.variant);
    if (editing && !duplicate) cart.splice(index, 0, item);
    else merge(cart, item);
    commitCart();
    if (editing) cartView();
    else sheet.close();
  };
  update();
}
function cartView() {
  if (!cart.length) {
    openSheet('Корзина','<div class="empty"><h3>Корзина пока пуста</h3><button class="primary" id="toShop">Выбрать товары</button></div>');
    $('toShop').onclick=()=>{sheet.close();browse();};
    return;
  }
  const {lines,subtotal}=quote(cart);
  const savings = lines.reduce((sum,line) => sum + Math.round(line.base * line.qty * 100) - line.sum, 0);
  const penza=contact.city==='Пенза' && contact.method!=='pickup';
  openSheet('Корзина',`
    ${penza ? '<div class="summary">'+(subtotal>=200000?'Доставка по Пензе бесплатна':'До бесплатной доставки ещё '+money(200000-subtotal))+'<progress max="200000" value="'+Math.min(subtotal,200000)+'"></progress></div>' : ''}
    <div id="lines">${lines.map((line,i)=>`<div class="line">
      <button class="editLine" data-edit="${i}" aria-label="Изменить: ${clean(line.name)}">
        <span class="thumb">${photo(products.get(line.id))}</span>
        <span><strong>${clean(line.name)}</strong><span class="editPack">${clean(line.variant)} · Изменить</span>
        <b>${money(line.sum)}</b> ${line.rate ? '<em>−'+line.rate+'%</em>' : ''}</span>
      </button>
      ${stepper(line.qty,'data-index="'+i+'"')}
    </div>`).join('')}</div>
    ${savings > 0 ? '<div class="row savedTotal"><span>Ваша экономия</span><b>'+money(savings)+'</b></div>' : ''}
    <div class="row"><span>Товары</span><strong>${money(subtotal)}</strong></div>
    <div class="actions"><button class="primary" id="next">Перейти к оформлению</button></div>`);
  $('lines').onclick=e=>{
    const edit=e.target.closest('[data-edit]');
    if (edit) {
      const i=Number(edit.dataset.edit);
      return productView(products.get(cart[i].id),i);
    }
    const btn=e.target.closest('[data-index]');
    if(!btn) return;
    const index=Number(btn.dataset.index);
    if((cart[index].qty+=Number(btn.dataset.shift))<=0) cart.splice(index,1);
    const top=content.scrollTop;
    commitCart();
    cartView();
    content.scrollTop=top;
  };
  $('next').onclick=checkout;
}
function checkout() {
  const {subtotal,lines}=quote(cart);
  openSheet('Получение заказа',`<form id="checkout" class="stack">
    <label>Город<select name="city"><option>Пенза</option><option>Москва</option></select></label>
    <label>Получение<select name="method"><option value="delivery">Доставка</option><option value="pickup">Самовывоз</option></select></label>
    <label>Телефон<input name="phone" type="tel" inputmode="tel" required maxlength="24" autocomplete="tel" placeholder="+7 999 000-00-00"></label>
    <label id="addressBox">Адрес доставки<input name="address" autocomplete="street-address" maxlength="250" placeholder="Улица, дом, квартира"></label>
    <label id="pointBox">Точка самовывоза<select name="point"></select><span class="muted" id="hint"></span></label>
    <label>Комментарий<textarea name="comment" maxlength="500" rows="2" placeholder="Пожелания к заказу"></textarea></label>
    <details class="review"><summary>Состав заказа · ${money(subtotal)}</summary>
      ${lines.map(line=>`<div class="row"><span>${clean(line.name)} · ${line.qty} × ${clean(line.variant)}</span><b>${money(line.sum)}</b></div>`).join('')}
    </details>
    <div class="summary" id="totals"></div>
    ${lines.some(i=>products.get(i.id).pricePerKg)?'<p class="muted">Вес и сумму уточним после взвешивания.</p>':''}
    <p class="error" role="alert" id="error" hidden></p>
    <div class="actions"><button class="primary" type="submit" id="submit">Оформить заказ</button></div>
  </form>`,cartView);
  const form=$('checkout'), f=form.elements;
  for(const k of ['city','method','phone','address','comment']) f[k].value=contact[k] || '';
  function points() {
    f.point.innerHTML=pickupPoints[f.city.value].map(v=>'<option>'+v+'</option>').join('');
    if(pickupPoints[f.city.value].includes(contact.point)) f.point.value=contact.point;
  }
  function refresh() {
    if (f.city.value!==contact.city) {
      f.address.value='';
      points();
    }
    Object.assign(contact,Object.fromEntries(new FormData(form)));
    $('city').value=contact.city;
    save('checkout',contact);
    const pickup=contact.method==='pickup';
    $('addressBox').hidden=pickup;
    $('pointBox').hidden=!pickup;
    f.address.required=!pickup;
    $('hint').textContent=contact.point==='Терновка'?'Пн, вт, чт, пт и вс. Время согласуем по телефону.':'Место и время согласуем по телефону.';
    const delivery=shipping(contact.city,contact.method,subtotal);
    $('totals').innerHTML='<div class="row">Товары <b>'+money(subtotal)+'</b></div><div class="row">'+(pickup?'Самовывоз':'Доставка')+' <b>'+(delivery===null?'По согласованию':delivery?money(delivery):'Бесплатно')+'</b></div>'+
      (delivery===null?'Стоимость доставки согласуем по телефону.':'<div class="row">Итого <b>'+money(subtotal+delivery)+'</b></div>');
  }
  points();
  form.oninput=refresh;
  form.onchange=refresh;
  refresh();
  form.onsubmit=async e=>{
    e.preventDefault();
    if(sending) return;
    refresh();
    const digits=contact.phone.replace(/\D/g,'');
    function error(text) {
      $('error').hidden=false;
      $('error').textContent=text;
      $('error').scrollIntoView({block:'nearest'});
    }
    if(!/^(?:7|8)?\d{10}$/.test(digits)) return error('Введите номер телефона из 10 или 11 цифр.');
    if(contact.method==='delivery' && contact.address.trim().length<5) return error('Укажите улицу и номер дома.');
    const payload=makePayload(lines,subtotal,contact,digits,tg?.initDataUnsafe?.user);
    sending=true;
    form.inert=true;
    $('back').disabled=$('close').disabled=true;
    $('error').hidden=true;
    $('submit').textContent='Отправляем заказ…';
    let ok=false;
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),60000);
    try {
      const response=await fetch('https://puzzlebot-webhook-handler1.onrender.com/order',{
        method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:controller.signal
      });
      ok=response.ok && (await response.json()).ok===true;
    } catch {} finally {
      clearTimeout(timer);
      sending=false;
      $('back').disabled=$('close').disabled=false;
      form.inert=false;
      $('submit').textContent='Оформить заказ';
    }
    if(!ok) return error('Нет подтверждения отправки. Корзина сохранена. Перед повтором проверьте сообщения магазина.');
    orders.unshift({date:Date.now(),city:contact.city,total:payload.total,method:contact.method,items:cart.slice()});
    orders.splice(40);
    save('sent-orders-v2',orders);
    contact.comment='';
    save('checkout',contact);
    cart.length=0;
    commitCart();
    orderView(true);
  };
}
function makePayload(lines,subtotal,details,digits,user) {
  const delivery=shipping(details.city,details.method,subtotal);
  const address=details.method==='pickup'?'Самовывоз · '+details.point:details.address.trim();
  const comment=details.method==='pickup'?'Самовывоз.':delivery===null?'Доставка по согласованию.':'Доставка: '+money(delivery)+'.';
  const data={
    type:'cart',source:'miniapp',currency:'RUB',meta:{ts:Date.now(),schema_ver:'v2'},
    contact:{phone:'+7'+digits.slice(-10),phone_raw:details.phone,city:details.city,address:details.city+', '+address,comment:[details.comment,comment].filter(Boolean).join(' ')},
    items:lines.map(i=>({id:i.id,name:i.name,group:i.group,variant:i.variant,qty:i.qty,unit_price_base:i.base,discount_rate:i.rate/100,unit_price:i.sum/100/i.qty,line_total:i.sum/100})),
    total:(subtotal+(delivery??0))/100
  };
  if(user) data.telegram={user:{id:user.id,username:user.username,first_name:user.first_name,last_name:user.last_name}};
  return data;
}
function orderView(justSent=false) {
  openSheet('Мои заказы',(justSent?'<strong>Заказ отправлен. Магазин свяжется с вами для подтверждения.</strong>':'')+
    (orders.length ? '<p class="muted">Отправленные заказы на этом устройстве</p>' + orders.map((order,index)=>
      `<div class="summary"><div class="row"><strong>${new Date(order.date).toLocaleDateString('ru-RU')} · ${clean(order.city)}</strong><b>${money(order.total*100)}</b></div>
       ${order.items.map(i=>'<p>'+clean(products.get(i.id)?.name || i.id)+' · '+clean(i.variant)+' × '+clean(i.qty)+'</p>').join('')}
       <button class="primary" data-repeat="${index}">Повторить заказ</button></div>`).join('') : '<p class="empty">Здесь появятся ваши заказы с этого устройства.</p>'));
  content.querySelectorAll('[data-repeat]').forEach(btn=>btn.onclick=()=>{
    const original=orders[Number(btn.dataset.repeat)].items;
    const copy=restore(original);
    if(copy.length!==original.length) return alert('Часть товаров больше недоступна.');
    if(cart.length && !confirm('Заменить текущую корзину товарами из этого заказа?')) return;
    cart.splice(0,cart.length,...copy);
    commitCart();
    cartView();
  });
}
$('basket').onclick=cartView;
$('history').onclick=()=>orderView();
render();
if(tg?.initDataUnsafe?.start_param==='orders') orderView();
