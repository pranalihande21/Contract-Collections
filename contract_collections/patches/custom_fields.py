import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

def execute():
    custom_fields = {
        "Contract": [
            {
                "fieldname": "contract_status",
                "label": "Contract Status",
                "fieldtype": "Select",
                "options": "Draft\nActive\nExpired\nCancelled",
                "insert_after": "is_signed"
            },
            {
                "fieldname": "contract_status",
                "label": "Contract Status",
                "fieldtype": "Select",
                "options": "Draft\nActive\nExpired\nCancelled",
                "insert_after": "is_signed"
            },
            {
                "fieldname": "mandate_id",
                "label": "Mandate Id",
                "fieldtype": "Data",
                "insert_after": "contract_status"
            },

            {
                "fieldname": "billing_cycle",
                "label": "Biiling Cycle",
                "fieldtype": "Select",
                "insert_after": "mandate_id"
            
            },

            {
                "fieldname": "signed_contract",
                "label": "Signed Contract",
                "fieldtype": "Attach",
                "insert_after": "party_full_name"
                

            },
            {
                "fieldname": "next_invoice_date",
                "label": "Next Invoice Date",
                "fieldtype": "Date",
                "insert_after": "signed_contract"

            },
             {
                "fieldname": "last_invoice_date",
                "label": "Last Invoice Date",
                "fieldtype": "Date",
                "insert_after": "next_invoice_date"

            },
             {
                "fieldname": "contract_value",
                "label": "Contract Value",
                "fieldtype": "Currency",
                "insert_after": "next_invoice_date"

            },

        ],
       "Sales Invoice":[{
           "fieldname": "reminder_sent",
            "label": "Reminder Sent",
            "fieldtype": "Check",
            "insert_after": "customer"
       }]
    }

    create_custom_fields(custom_fields, update=True)
