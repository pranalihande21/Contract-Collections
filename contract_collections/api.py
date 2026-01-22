import frappe
import razorpay  

@frappe.whitelist()
def create_razorpay_order(invoice):
    inv = frappe.get_doc("Sales Invoice", invoice)
    frappe.log_error("invoice",invoice)

    client = razorpay.Client(auth=("rzp_test_S6QCfbyyCuVpx", "G8ykx6xTmLF8QXgdKHZZdv"))
    data = {
        "amount": int(inv.outstanding_amount * 100),
        "currency": "INR",
        "receipt": inv.name,
        "payment_capture": 1
    }
    order = client.order.create(data)

    return {
        "razorpay_order_id": order["id"],
        "amount": order["amount"],
        "key_id": "rzp_test_S6QCfbyyCuVpx"
    }

@frappe.whitelist()
def mark_invoice_paid(invoice, razorpay_payment_id, razorpay_order_id, razorpay_signature):
    inv = frappe.get_doc("Sales Invoice", invoice)
    frappe.log_error("inv",inv)

    pe = frappe.new_doc("Payment Entry")
    pe.payment_type = "Receive"
    pe.party_type = "Customer"
    pe.party = inv.customer
    pe.paid_amount = inv.outstanding_amount
    pe.received_amount = inv.outstanding_amount
    pe.reference_no = razorpay_payment_id
    pe.reference_date = frappe.utils.nowdate()
    pe.mode_of_payment = "Bank Draft"
    pe.target_exchange_rate=1
    pe.paid_to="Cash - A"
    pe.paid_from ="Debtors - A"
   
    pe.append("references", {
        "reference_doctype": "Sales Invoice",
        "reference_name": inv.name,
        "allocated_amount": inv.outstanding_amount
    })

    pe.insert(ignore_permissions=True)
    frappe.log_error("payment",pe.name)
    pe.submit()

    return {"status": "success"}


def execute():
    """
    Scheduled job to create auto-invoices for active contracts
    and send payment reminders via Email and WhatsApp
    """
    send_invoice_reminder_function()


def send_invoice_reminder_function():
    """Main execution function"""
    
    def send_invoice_reminder(invoice_name):
        """Send invoice reminder via Email and WhatsApp"""
        invoice = frappe.get_doc("Sales Invoice", invoice_name)
        if invoice.custom_reminder_sent or invoice.outstanding_amount <= 0:
            return
        
        recipient_email = frappe.db.get_value("Address", invoice.customer_address, 'email_id')
        recipient_phone = frappe.db.get_value("Address", invoice.customer_address, 'phone')
        
      
        if recipient_email:
            send_email_reminder(invoice, recipient_email)
        else:
            frappe.log_error(f"No email found for invoice {invoice_name}")
        
       
        if recipient_phone:
            send_whatsapp_reminder(invoice, recipient_phone)
            send_auto_call_reminder(invoice, recipient_phone)
        else:
            frappe.log_error(f"No phone number found for invoice {invoice_name}")
        
        frappe.db.set_value(
            "Sales Invoice",
            invoice.name,
            "custom_reminder_sent",
            1
        )

    def send_email_reminder(invoice, recipient_email):
        """Send email reminder for invoice payment"""
        try:
            template = frappe.get_doc("Email Template", "Invoice Payment Reminder")
            frappe.log_error("template", template)
            
            subject = frappe.render_template(template.subject, {
                "doc": invoice
            })
            frappe.log_error("subject", subject)
            
            message = frappe.render_template(template.response, {
                "doc": invoice
            })
            
            frappe.sendmail(
                recipients=recipient_email,
                subject=subject,
                message=message,
                content_type="html",  
                reference_doctype="Sales Invoice",
                reference_name=invoice.name
            )
            frappe.log_error(f"Email sent successfully to {recipient_email} for invoice {invoice.name}")
        except Exception as e:
            frappe.log_error(f"Email sending failed for invoice {invoice.name}: {str(e)}")

    def send_whatsapp_reminder(invoice, recipient_phone):
        """Send WhatsApp reminder via webhook/API (placeholder implementation)"""
        try:
            # Format phone number (remove spaces, dashes, etc.)
            phone = recipient_phone.replace(" ", "").replace("-", "").replace("+", "")
            
            # Prepare WhatsApp message
            message = f"""
                Hello {invoice.customer},

                This is a payment reminder for your invoice.

                Invoice Number: {invoice.name}
                Amount: {invoice.currency} {invoice.grand_total}
                Due Date: {invoice.due_date}
                Outstanding: {invoice.currency} {invoice.outstanding_amount}

                Please make the payment at your earliest convenience.

                Thank you!
            """.strip()
            
            # Prepare webhook payload
            whatsapp_payload = {
                "phone": phone,
                "message": message,
                "invoice_id": invoice.name,
                "customer": invoice.customer,
                "amount": invoice.grand_total,
                "currency": invoice.currency,
                "due_date": str(invoice.due_date)
            }
            
            whatsapp_api_url = frappe.conf.get("whatsapp_api_url") or "https://api.whatsapp.example.com/send"
            whatsapp_api_key = frappe.conf.get("whatsapp_api_key") or "whatsapp_api_key"
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {whatsapp_api_key}"
            }
    
            frappe.log_error(
                title=f"WhatsApp Reminder Sent - Invoice {invoice.name}",
                message=f"Phone: {phone}\nPayload: {frappe.as_json(whatsapp_payload)}"
            )
            
            frappe.log_error(f"WhatsApp reminder sent successfully to {phone} for invoice {invoice.name}")
            
        except Exception as e:
            frappe.log_error(f"WhatsApp sending failed for invoice {invoice.name}: {str(e)}")

    def send_auto_call_reminder(invoice, recipient_phone):
        """Optional: Trigger auto-call reminder (beta feature - placeholder)"""
        try:
            phone = recipient_phone.replace(" ", "").replace("-", "").replace("+", "")
            
            call_payload = {
                "phone": phone,
                "invoice_id": invoice.name,
                "customer": invoice.customer,
                "amount": invoice.grand_total,
                "due_date": str(invoice.due_date),
                "message_script": f"Hello, this is a payment reminder for invoice {invoice.name}. Amount due is {invoice.currency} {invoice.outstanding_amount}. Please make payment by {invoice.due_date}."
            }
        
            call_api_url = frappe.conf.get("auto_call_api_url") or "https://api.autocall.example.com/trigger"
            
            frappe.log_error(
                title=f"Auto Call Reminder - Invoice {invoice.name}",
                message=f"Phone: {phone}\nPayload: {frappe.as_json(call_payload)}"
            )
            
        except Exception as e:
            frappe.log_error(f"Auto call failed for invoice {invoice.name}: {str(e)}")

    today_date = frappe.utils.today()
    frappe.log_error("today_date", today_date)

    contracts = frappe.get_all(
        "Contract",
        filters={
            "contract_status": "Active",
            "next_invoice_date": ["<=", today_date],
            "party_type": "Customer"
        },

        fields=[
            "name",
            "party_name",
            "billing_cycle",
            "contract_value",
            "next_invoice_date",
            "last_invoice_date"
        ]
    )
    frappe.log_error("contracts from py side", contracts)

    for c in contracts:
     
        existing = frappe.get_all(
            "Sales Invoice",
            filters={
                "customer": c.party_name,
                "posting_date": today_date,
            
            }
        )
        if existing:
            frappe.log_error(f"Invoice already exists for {c.name}", existing)
            continue
        
        invoice = frappe.new_doc("Sales Invoice")
        invoice.customer = c.party_name
        invoice.due_date = today_date
        invoice.remarks = f"Auto invoice for Contract {c.name}"
        invoice.append("items", {
            "item_code": "CONTRACT-SERVICE",
            "qty": 1,
            "rate": c.contract_value or 0
        })
        invoice.insert(ignore_permissions=True)
        invoice.submit()
    
        send_invoice_reminder(invoice.name)
        
        if c.billing_cycle == "Monthly":
            next_date = frappe.utils.add_months(c.next_invoice_date, 1)
        elif c.billing_cycle == "Quarterly":
            next_date = frappe.utils.add_months(c.next_invoice_date, 3)
        else: 
            next_date = frappe.utils.add_months(c.next_invoice_date, 12)
        
     
        frappe.db.set_value("Contract", c.name, {
            "last_invoice_date": c.next_invoice_date,
            "next_invoice_date": next_date
        })
    
@frappe.whitelist()
def activate_contract(contract_name):
    contract_name = frappe.form_dict.get("contract_name")
   
    contract = frappe.get_doc("Contract", contract_name)
    if contract:
        contract.contract_status = "Active"
        contract.last_invoice_date = None
        contract.next_invoice_date = contract.start_date
        contract.save()
