# Yalnız oxuyur, heç nə dəyişmir. Bu ayın hesabat komponentlərini göstərir.
import datetime
from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from tenants.models import Shop
from repairs.models import RepairPayment, RepairStatus
from finance.models import CashTransaction, TransactionType as T

today = timezone.now().date(); start = today.replace(day=1)
for shop in Shop.objects.all():
    pays = RepairPayment.objects.filter(repair__shop=shop, paid_at__date__gte=start).exclude(repair__status=RepairStatus.CANCELLED).select_related("repair","repair__customer")
    if not pays.exists(): continue
    print("=== MAĞAZA:", shop)
    sales = cost = Decimal("0")
    for p in pays:
        r = p.repair
        c = (r.cost_price * p.amount / r.sale_price) if (r.sale_price and r.cost_price) else Decimal("0")
        sales += p.amount; cost += c
        print(f"  {r.number} {r.customer.full_name[:22]:22} ödəniş {p.amount} maya-payı {c:.2f}")
    print("SATIŞ:", sales, "| TƏMİRLƏRİN MAYASI:", round(cost,2), "| mənfəət:", round(sales-cost,2))
    q = CashTransaction.objects.filter(shop=shop, created_at__date__gte=start)
    f = lambda **k: q.filter(**k).aggregate(s=Sum("amount"))["s"] or 0
    print("repair=NULL SUPPLIER_PAYMENT (köhnə kodda İKİNCİ DƏFƏ maya sayılan):", f(type=T.SUPPLIER_PAYMENT, repair__isnull=True))
    print("   onun təchizatçısızı:", f(type=T.SUPPLIER_PAYMENT, repair__isnull=True, supplier__isnull=True))
    print("XƏRC:", f(type=T.EXPENSE), "| REFUND:", f(type=T.REFUND), "| ƏL İLƏ GƏLİR:", f(type=T.INCOME, repair__isnull=True))
