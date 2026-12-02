"""Field name equivalents reviewed from template keys, without comparing values."""
import re
from evaluate_v5 import PILOT, PILOT_ALIASES


def pairs(raw):
    return dict(x.split("=",1) for x in raw.split())


EMP = pairs("""
company.business_reg_no=company.biz_no company.tel=company.phone document.number=doc_no doc.number=doc_no
employee.resident_reg_no=employee.rrn employment.duties=employment.duty issue.date=issue_date
issuer.ceo_name=company.ceo issue.ceo_name=company.ceo issuer.company_name=company.name footer.company_name=company.name
submission.purpose=purpose submission.recipient=submit_to purpose.submit_to=submit_to purpose.usage=purpose
subject.address=employee.address subject.name=employee.name subject.rrn=employee.rrn
""")
HANA = pairs("""
application.agent_id_no=대리인실명번호 sign.agent_id_no=대리인실명번호 application.applicant_name=signer2.name sign.applicant=signer2.name
auto_service.withdrawal_account_no=인출계좌번호 auto.withdraw_account_no=인출계좌번호 beneficiary.account_no=수취인계좌번호
beneficiary.name=foreign.name beneficiary_bank.bank_code=은행코드2 bene_bank.code=은행코드2 beneficiary_bank.name=은행명2 bene_bank.name=은행명2
import_payment.advance_remittance=사전송금방식국내통관전수입대금을지급 prepay.method=사전송금방식국내통관전수입대금을지급
import_payment.applicant_name=signer5.name trade.applicant=signer5.name
import_payment.goods_receipt_expected_date=대금송금후물품수령예정일 prepay.expected_receipt_date=대금송금후물품수령예정일
remittance.existing_ref_no=과거송금번호 remit.existing_ref_no=과거송금번호 remittance.purpose=송금목적 remit.purpose=송금목적
sender.account_no=보내는분계좌번호 applicant.account_no=보내는분계좌번호 sender.id_no=customer.rrn applicant.id_no=customer.rrn
settlement_bank.name=은행명 pay_bank.name=은행명 settlement_bank.swift_bic=은행코드 pay_bank.swift_bic=은행코드
withdrawal.account_holder_name=signer.name sign.account_holder_name=signer.name
""")
# Source key "통화금액" is intentionally left unmapped: its printed region
# describes a branch address rather than the annotated currency/amount.

SONNET_REMIT = pairs("""
applicant.address=remitter.address applicant.company=remitter.company applicant.id_no=remitter.rrn
applicant.name=remitter.name applicant.name_en=remitter.name_en applicant.tel=remitter.phone
bank.account_no=beneficiary.account_no bank.branch_address=beneficiary.bank_address bank.swift_bic=beneficiary.swift
bank.name=beneficiary.bank_name hdr.bank_code=bank.name
bankuse.branch=bank_use.branch bankuse.fee=bank_use.fee bankuse.krw_amount=bank_use.krw_amount bankuse.rate=bank_use.rate
bankuse.ref_no=bank_use.ref_no bankuse.telex=bank_use.cable_fee bankuse.total=bank_use.total
remit.amount=remittance.amount remit.currency=remittance.currency remit.documents=remittance.documents
remit.message=remittance.message remit.purpose_code=remittance.purpose_code sign.date=date sign.applicant_name=signature
""")

PAY = pairs("""
company.name=company document.period=title_month document.title=doc_title earnings.total=pay_total deductions.total=deduction_total
employee.birth_date=employee.birth payment_date=pay_date work.family_count=work.family work.total_hours=work.hours
title=doc_title subtitle=title_month employee.id=employee.employee_no deduction.total=deduction_total pay.total=pay_total
""")
TAX = pairs("""
earner.resident_reg_no=earner.rrn income.current.bonus=work.bonus income.current.business_reg_no=work.biz_no
income.current.salary=work.salary income.current.total=work.total income.current.work_period=work.period income.current.workplace_name=work.company
nontaxable.current.meal_allowance=nontax.meal nontaxable.current.total=nontax.total
payer.business_reg_no=payer.biz_no payer.company_name=payer.name payer.representative_name=payer.ceo
receipt.attribution_year=year receipt.issue_date=issue_date receipt.recipient=tax_office
tax.determined.income_tax=tax.final_income tax.determined.local_income_tax=tax.final_local
tax.prepaid_current.income_tax=tax.prepaid_income tax.prepaid_current.local_income_tax=tax.prepaid_local
tax.withholding_balance.income_tax=tax.diff_income tax.withholding_balance.local_income_tax=tax.diff_local
income.bonus=work.bonus income.salary=work.salary income.total=work.total payee.address=earner.address payee.name=earner.name payee.rrn=earner.rrn
payer.corp_name=payer.name payer.rep_name=payer.ceo recipient=tax_office tax.determined.income=tax.final_income
tax.determined.local=tax.final_local tax.net.income=tax.diff_income tax.net.local=tax.diff_local
tax.paid_current.income=tax.prepaid_income tax.paid_current.local=tax.prepaid_local work.name=work.company
""")


def named_aliases(form, case, raw_ids):
    if form==PILOT:
        return PILOT_ALIASES if case.startswith("opus_") else SONNET_REMIT
    if form!="pay_stub":
        return {"employment_certificate":EMP, "hana_official_199":HANA, "withholding_receipt":TAX}.get(form,{})
    out=dict(PAY)
    for key in raw_ids:
        for source,target in ((r"calculation\.row(\d+)\.(category|formula|amount)","calc_methods"),
                              (r"calc\.(\d+)\.(category|formula|amount)","calc_methods"),
                              (r"deductions\.item(\d+)\.(name|amount)","deductions"),
                              (r"deduction\.(\d+)\.(name|amount)","deductions"),
                              (r"earnings\.monthly\.item(\d+)\.(name|amount)","payments"),
                              (r"pay\.monthly\.(\d+)\.(name|amount)","payments")):
            m=re.fullmatch(source,key)
            if m:
                i,name=m.groups()
                out[key]=f"{target}.{int(i)-1}."+{"category":"item","formula":"method"}.get(name,name)
    return out
