# Ləğv edilmiş alışlara səhv yazılmış (ləğvdən SONRA edilmiş) təchizatçı ödənişlərini
# həmin təchizatçının açıq alışlarına (FIFO) köçürür. APPLY=1 olmasa heç nə dəyişmir.
import os
from decimal import Decimal
from django.db import transaction
from suppliers.models import SupplierPurchase, SupplierPurchasePayment, PurchaseStatus
from repairs.models import RepairStatusHistory, RepairStatus

APPLY = os.environ.get("APPLY") == "1"
print("REJİM:", "TƏTBİQ" if APPLY else "YOXLAMA (heç nə dəyişmir)")

def open_purchases(supplier):
    return [p for p in supplier.purchases.exclude(status=PurchaseStatus.CANCELLED).order_by("purchased_at", "id")
            if p.paid_amount < p.amount]

with transaction.atomic():
    for cp in SupplierPurchase.objects.filter(status=PurchaseStatus.CANCELLED, paid_amount__gt=0):
        h = (RepairStatusHistory.objects.filter(repair=cp.repair, status=RepairStatus.CANCELLED)
             .order_by("-changed_at").first()) if cp.repair_id else None
        if not h:
            print(f"#{cp.id}: ləğv tarixi tapılmadı, keçildi"); continue
        late = [x for x in cp.payments.all() if x.paid_at > h.changed_at]
        print(f"#{cp.id} ({cp.supplier.name}) ləğv: {h.changed_at:%d.%m.%Y %H:%M}, paid={cp.paid_amount}, ləğvdən sonrakı ödənişlər: {[(x.id, str(x.amount)) for x in late]}")
        for pay in late:
            left = pay.amount
            for target in open_purchases(cp.supplier):
                if left <= 0: break
                a = min(left, target.amount - target.paid_amount)
                print(f"   {a} AZN: #{cp.id} -> #{target.id}")
                if APPLY:
                    target.paid_amount += a; target.save(update_fields=["paid_amount"])
                    SupplierPurchasePayment.objects.create(purchase=target, amount=a, paid_at=pay.paid_at, method=pay.method)
                left -= a
            moved = pay.amount - left
            if left > 0: print(f"   DİQQƏT: {left} AZN üçün açıq alış qalmadı (köçürülmədi)")
            if APPLY and moved > 0:
                cp.paid_amount -= moved; cp.save(update_fields=["paid_amount"])
                if left > 0: pay.amount = left; pay.save(update_fields=["amount"])
                else: pay.delete()
    if not APPLY: transaction.set_rollback(True)
print("Bitdi.")
