"""Чистые правила каталога и расчёта. Все суммы в копейках, все веса в граммах."""
import json,re,uuid
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent
CATALOG=json.loads((ROOT/'catalog.json').read_text(encoding='utf8'))
PRODUCTS={p['id']:p for p in CATALOG['products']}
CHEESE={'brined','soft','hard','rolls'}
POINTS={'Пенза':['Центр','Терновка'],'Москва':['Метро «Киевская»']}
STATUSES={'new':'Заказ получен','awaiting':'Ожидает согласования','confirmed':'Подтверждён','ready':'Готов к самовывозу','dispatched':'Курьер в пути','done':'Завершён','cancelled':'Отменён'}

class ApiError(Exception):
    def __init__(self,status,reason): self.status=status; self.reason=reason
def check(ok,why,status=400):
    if not ok: raise ApiError(status,why)
def now(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def j(obj): return json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def integer(x): return type(x) is int
def money(k): return f'{k//100:,}'.replace(',',' ')+(f',{k%100:02}' if k%100 else '')+' ₽'
def text_field(v,key,size):
    raw=v.get(key,'')
    check(isinstance(raw,str),'Проверьте поле «'+key+'».')
    s=raw.strip()
    check(len(s)<=size and not any(ord(c)<32 and c not in '\n\t' for c in s),'Поле слишком длинное или содержит лишние символы.')
    return s
def contact_fields(data,full):
    check(isinstance(data,dict),'Укажите способ получения.')
    city=data.get('city');method=data.get('method')
    check(isinstance(city,str) and city in POINTS and method in ('pickup','delivery'),'Выберите город и способ получения.')
    out={'city':city,'method':method}
    for key,maxlen in [('name',90),('phone',32),('address',400),('point',90),('comment',600)]:
        out[key]=text_field(data,key,maxlen)
    if full:
        check(1<=len(out['name'])<=90,'Как к вам обращаться?')
        check(bool(re.fullmatch(r'[\d\s()+-]+',out['phone'])),'Проверьте номер телефона.')
        digits=re.sub(r'\D','',out['phone'])
        if len(digits)==10:digits='7'+digits
        check(len(digits)==11 and digits[0] in '78' and digits.isascii(),'Введите российский номер телефона.')
        out['phone']='+7'+digits[-10:]
        if method=='pickup':check(out['point'] in POINTS[city],'Выберите точку самовывоза.')
        else:check(len(out['address'])>=5,'Укажите улицу и номер дома.')
    if method=='pickup':out['address']=''
    else:out['point']=''
    return out
def normalise(items):
    check(isinstance(items,list) and 1<=len(items)<=120,'В корзине должно быть от 1 до 120 позиций.')
    merged={}
    for l in items:
        check(isinstance(l,dict),'Проверьте состав корзины.')
        pid=l.get('id');opt=l.get('option');fl=l.get('flavor','');q=l.get('qty')
        check(isinstance(pid,str) and pid in PRODUCTS,'Одного из товаров больше нет в каталоге.')
        p=PRODUCTS[pid]
        check(isinstance(opt,str) and any(o['label']==opt for o in p['options']),'Выберите доступную фасовку.')
        check(isinstance(fl,str) and (fl in p['flavors'] if p['flavors'] else fl==''),'Выберите доступный вкус.')
        check(integer(q) and 1<=q<=99,'Допустимо от 1 до 99 единиц одной позиции.')
        key=(pid,opt,fl);merged[key]=merged.get(key,0)+q
        check(merged[key]<=99,'Слишком много одинаковых единиц товара.')
    return [{'id':pid,'option':opt,'flavor':fl,'qty':q} for (pid,opt,fl),q in merged.items()]
def price(lines,contact,weights=None,manual=None):
    if weights is not None:check(isinstance(weights,list) and len(weights)==len(lines),'Укажите итоговый вес для каждой весовой позиции.')
    sums={}; rows=[]
    for i,line in enumerate(lines):
        p=PRODUCTS[line['id']];o=next(o for o in p['options'] if o['label']==line['option'])
        g=o['grams']*line['qty']; act=weights[i] if weights is not None else None
        if act is not None:
            check(integer(act) and 1<=act<=1000000 and p['weightPriced'],'Некорректный фактический вес.')
            g=act
        sums[p['id']]=sums.get(p['id'],0)+g
        # Millicopecks preserve fractional gram-priced amounts through the discount.
        milli=(p['kgKopecks']*g if p['weightPriced'] else o['unitKopecks']*line['qty']*1000)
        rows.append((p,line,g,milli))
    out=[];sub=save=0
    for p,l,g,milli in rows:
        agg=sums[p['id']]
        pct=(15 if agg>=1000 else 10 if agg>=700 else 5 if agg>=500 else 0) if p['group'] in CHEESE else 0
        base=(milli+500)//1000;total=(milli*(100-pct)+50000)//100000
        sub+=total;save+=base-total
        out.append({**l,'name':p['name'],'grams':g,'baseKopecks':base,'totalKopecks':total,'discountPct':pct,'weightPriced':p['weightPriced']})
    if contact['method']=='pickup':fee=0
    elif contact['city']=='Пенза':fee=0 if sub>=200000 else 20000 if sub>=100000 else 30000
    else:fee=manual
    if fee is not None:check(integer(fee) and 0<=fee<=10000000,'Проверьте стоимость доставки.')
    return {'lines':out,'subtotalKopecks':sub,'savingKopecks':save,'deliveryKopecks':fee,'totalKopecks':None if fee is None else sub+fee}
def new_order(user,body):
    c=contact_fields(body.get('contact'),True);lines=normalise(body.get('lines'));q=price(lines,c);t=now()
    return {'id':uuid.uuid4().hex,'version':1,'createdAt':t,'updatedAt':t,'status':'new','ownerId':user,'contact':c,'lines':lines,'initialQuote':q,'quote':q,'history':[{'status':'new','at':t}]}
def update_order(o,user,operator,body,action):
    own=o['ownerId']==user
    check(own or operator,'Заказ не найден.',404)
    check(integer(body.get('version')) and body['version']==o['version'],'Заказ уже изменился. Обновите список.',409)
    s=o['status'];next_s=s
    if action=='edit':
        check(own,'Только покупатель может менять состав заказа.',403)
        check(s=='new','Заказ уже нельзя редактировать.',409)
        c=contact_fields(body.get('contact'),True);lines=normalise(body.get('lines'))
        q=price(lines,c);o.update(contact=c,lines=lines,quote=q,initialQuote=q)
    elif action=='confirm':
        check(operator,'Доступно только оператору.',403);check(s=='new','Заказ уже обработан.',409)
        manual=body.get('deliveryKopecks')
        if o['contact']['city']=='Москва' and o['contact']['method']=='delivery':
            check(integer(manual) and manual>=0,'Укажите стоимость московской доставки.')
        q=price(o['lines'],o['contact'],body.get('actualGrams'),manual);old=o['initialQuote']['totalKopecks']
        next_s='awaiting' if old is None or q['totalKopecks']>old else 'confirmed';o['quote']=q
    elif action=='accept':
        check(own,'Сумму подтверждает покупатель.',403);check(s=='awaiting','Сейчас согласование не требуется.',409);next_s='confirmed'
    elif action=='cancel':
        check(s in (('new','awaiting','confirmed') if operator else ('new','awaiting')),'Заказ уже нельзя отменить.',409);next_s='cancelled'
    elif action in ('ready','dispatch','complete'):
        check(operator,'Доступно только оператору.',403)
        if action=='complete':
            check(s in ('ready','dispatched'),'Сначала отметьте выдачу или доставку.',409);next_s='done'
        else:
            check(s=='confirmed','Заказ ещё не подтверждён обеими сторонами.',409)
            check((action=='ready')==(o['contact']['method']=='pickup'),'Действие не подходит для способа получения.',409)
            next_s='ready' if action=='ready' else 'dispatched'
    else:raise ApiError(400,'Неизвестное действие.')
    t=now();o.update(status=next_s,version=o['version']+1,updatedAt=t);o['history'].append({'status':next_s,'at':t,'event':action})
    return o
