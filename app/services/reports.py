"""Түсім төлем күнімен, сатылым қызмет күнімен есептеледі."""
from collections import defaultdict
from datetime import timedelta,datetime,time
from decimal import Decimal
from io import BytesIO,StringIO
import csv
from ..database.models import now
from ..security import require
from .salon import DONE,money

METHODS={'Cash':'Қолма-қол','Card':'Карта','Kaspi':'Kaspi'}
STATUSES={'Booked':'Жоспарланған','Waiting':'Кезекте','InProgress':'Қызмет көрсетілуде','Completed':'Төлем күтілуде','Paid':'Төленген','Closed':'Аяқталған','Cancelled':'Бас тартылған','NoShow':'Келмеді'}

def report(s,start=None,end=None):
    start=start or now().date()-timedelta(days=29);end=end or now().date()
    require(start<=end and (end-start).days<=366,'Есеп аралығы 1–367 күн болсын.')
    ap=[a for a in s['appointments'] if start<=a.startsAt.date()<=end];aids={a.id for a in ap}
    payments=[p for p in s['payments'] if start<=p.paymentDate.date()<=end];orders={o.id:o for o in s['orders']};users={u.id:u for u in s['users']}
    expenses=sorted((x for x in s['expenses'] if x.isActive and start<=x.expenseDate<=end),key=lambda x:(x.expenseDate,x.id),reverse=True)
    sales=[o for o in s['orders'] if o.appointmentId in aids and o.currentStatus in DONE]
    total=sum((p.amountPaid for p in payments),Decimal(0));paid_orders={p.orderId for p in payments}
    row=lambda name,count,amount:dict(name=name,count=count,amount=amount)
    daily=[]
    for i in range((end-start).days+1):
        day=start+timedelta(days=i);ids={a.id for a in ap if a.startsAt.date()==day};sold=[o for o in sales if o.appointmentId in ids]
        daily_revenue=sum(p.amountPaid for p in payments if p.paymentDate.date()==day)
        daily_expenses=sum(x.amount for x in expenses if x.expenseDate==day)
        daily.append(dict(date=day,appointments=len(ids),salesCount=len(sold),revenue=daily_revenue,salesAmount=sum(o.finalPrice for o in sold),expenseAmount=daily_expenses,netResult=daily_revenue-daily_expenses))
    services=[]
    for svc in s['services']:
        items=[x for x in s['order_items'] if x.serviceId==svc.id]
        count=sum(x.quantity for x in items if orders[x.orderId].appointmentId in aids and orders[x.orderId].currentStatus not in ('Cancelled','NoShow'))
        share=Decimal(0)
        for p in payments:
            o=orders[p.orderId]
            if o.finalPrice:share+=p.amountPaid/o.finalPrice*sum(x.totalPrice for x in items if x.orderId==o.id)*(1-o.discountPercent/100)
        services.append(row(svc.name,count,money(share)))
    expense_total=sum((x.amount for x in expenses),Decimal(0))
    return dict(fromDate=start,toDate=end,appointments=len(ap),completed=sum(a.status in DONE for a in ap),cancelled=sum(a.status in ('Cancelled','NoShow') for a in ap),revenue=total,expenses=expense_total,netProfit=total-expense_total,
        averageCheck=money(total/len(paid_orders)) if paid_orders else Decimal(0),salesAmount=sum(o.finalPrice for o in sales),salesCount=len(sales),
        outstanding=sum(max(Decimal(0),o.finalPrice-sum(p.amountPaid for p in s['payments'] if p.orderId==o.id)) for o in sales),daily=daily,
        services=sorted(services,key=lambda x:x['count'],reverse=True),
        masters=[row(u.fullName,sum(a.masterId==u.id for a in ap),sum(p.amountPaid for p in payments if orders[p.orderId].masterId==u.id)) for u in s['users'] if u.roleId==3],
        clients=[row(u.fullName,sum(a.clientId==u.id for a in ap),sum(p.amountPaid for p in payments if orders[p.orderId].clientId==u.id)) for u in s['users'] if u.roleId==4],
        statuses=[row(label,sum(a.status==key for a in ap),0) for key,label in STATUSES.items()],months=[],overdue=[],
        paymentMethods=[row(label,sum(p.paymentMethod==key for p in payments),sum(p.amountPaid for p in payments if p.paymentMethod==key)) for key,label in METHODS.items() if any(p.paymentMethod==key for p in payments)],
        paymentDetails=[dict(date=p.paymentDate,orderNumber=orders[p.orderId].orderNumber,client=users[orders[p.orderId].clientId].fullName,method=METHODS[p.paymentMethod],amount=p.amountPaid) for p in sorted(payments,key=lambda p:p.paymentDate,reverse=True)],
        expenseDetails=[dict(id=x.id,date=x.expenseDate,category=x.category,description=x.description,amount=x.amount) for x in expenses])

def safe_text(value):
    text=str(value)
    return "'"+text if text[:1] in ('=','+','-','@','\t','\r') else text

def csv_report(r):
    output=StringIO(newline='');writer=csv.writer(output,delimiter=';');writer.writerow(['Бөлім','Көрсеткіш','Саны','Сома, ₸'])
    for key,title in [('services','Қызметтер'),('masters','Шеберлер'),('clients','Клиенттер'),('statuses','Күйлер')]:
        for row in r[key]:writer.writerow([title,safe_text(row['name']),row['count'],row['amount']])
    for key,label in [('revenue','Түскен түсім'),('expenses','Тіркелген шығын'),('netProfit','Тіркелген шығыннан кейінгі нәтиже'),('salesAmount','Жалпы сатылым'),('outstanding','Төлем қалдығы')]:writer.writerow(['Қорытынды',label,0,r[key]])
    for row in r['daily']:writer.writerow(['Күндік түсім',row['date'],row['appointments'],row['revenue']]);writer.writerow(['Күндік сатылым',row['date'],row['salesCount'],row['salesAmount']])
    return ('\ufeff'+output.getvalue()).encode('utf-8')

def integration_1c_csv(s,start,end):
    """1С-та қолмен импорттауға арналған тұрақты кілттері бар төлем/шығын реестрі."""
    output=StringIO(newline='');writer=csv.writer(output,delimiter=';')
    writer.writerow(['СыртқыКілт','ҚұжатТүрі','Күні','ТапсырысНөмірі','Клиент','Қызметтер','Сома','Валюта','ТөлемТәсілі','ШығынСанаты','Түсіндірме'])
    orders={x.id:x for x in s['orders']};users={x.id:x for x in s['users']};appointments={x.id:x for x in s['appointments']}
    services={x.id:x for x in s['services']};links=s['appointment_services']
    for payment in sorted((x for x in s['payments'] if start<=x.paymentDate.date()<=end),key=lambda x:(x.paymentDate,x.id)):
        order=orders.get(payment.orderId)
        if not order:continue
        appointment=appointments.get(order.appointmentId)
        names=', '.join(services[x.serviceId].name for x in links if appointment and x.appointmentId==appointment.id and x.serviceId in services)
        writer.writerow([f'PAY-{payment.id}','Төлем',payment.paymentDate.strftime('%Y-%m-%d %H:%M:%S'),order.orderNumber,users.get(order.clientId).fullName if users.get(order.clientId) else '',names,payment.amountPaid,'KZT',METHODS.get(payment.paymentMethod,payment.paymentMethod),'',''])
    for expense in sorted((x for x in s['expenses'] if x.isActive and start<=x.expenseDate<=end),key=lambda x:(x.expenseDate,x.id)):
        writer.writerow([f'EXP-{expense.id}','Шығын',expense.expenseDate.isoformat(),'','','',expense.amount,'KZT','',expense.category,expense.description])
    return ('\ufeff'+output.getvalue()).encode('utf-8')

def excel_report(r):
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    from openpyxl.utils import get_column_letter
    book=Workbook();book.remove(book.active)
    sheets=[('Қорытынды',['Көрсеткіш','Мән'],[['Түскен түсім, ₸',r['revenue']],['Тіркелген шығын, ₸',r['expenses']],['Тіркелген шығыннан кейінгі нәтиже, ₸',r['netProfit']],['Жалпы сатылым, ₸',r['salesAmount']],['Төлем қалдығы, ₸',r['outstanding']],['Сатылымдар саны',r['salesCount']],['Орташа чек, ₸',r['averageCheck']]]),
        ('Күндер',['Күні','Қабылдаулар','Сатылымдар','Түсім, ₸','Сатылым, ₸'],[[d['date'],d['appointments'],d['salesCount'],d['revenue'],d['salesAmount']] for d in r['daily']]),
        ('Төлемдер',['Уақыты','Тапсырыс','Клиент','Тәсілі','Сома, ₸'],[[p['date'],p['orderNumber'],p['client'],p['method'],p['amount']] for p in r['paymentDetails']]),
        ('Қызметтер',['Қызмет','Саны','Түсім үлесі, ₸'],[[x['name'],x['count'],x['amount']] for x in r['services']]),
        ('Шеберлер',['Шебер','Қабылдаулар','Түсім, ₸'],[[x['name'],x['count'],x['amount']] for x in r['masters']]),
        ('Шығындар',['Күні','Санаты','Сипаттамасы','Сома, ₸'],[[x['date'],x['category'],x['description'],x['amount']] for x in r['expenseDetails']])]
    for title,headers,rows in sheets:
        ws=book.create_sheet(title);ws.append(['SÄN · '+title]);ws.append([f"{r['fromDate']} — {r['toDate']}"]);ws.append([]);ws.append(headers)
        for values in rows:
            ws.append([safe_text(v) if isinstance(v,str) else float(v) if isinstance(v,Decimal) else v for v in values])
        for cell in ws[4]:cell.fill=PatternFill('solid',fgColor='28251F');cell.font=Font(color='FFFFFF',bold=True);cell.alignment=Alignment(wrap_text=True)
        ws.freeze_panes='A5';ws.auto_filter.ref=f'A4:{get_column_letter(len(headers))}{ws.max_row}'
        for i in range(1,len(headers)+1):ws.column_dimensions[get_column_letter(i)].width=42 if i==1 else 26
    output=BytesIO();book.save(output);return output.getvalue()
