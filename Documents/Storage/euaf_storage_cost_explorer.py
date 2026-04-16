#!/usr/bin/env python3
"""
EUAF Storage Report - Last Complete Month
Generates storage report across all EUAF accounts and services
"""

import boto3
import sys
import os
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from collections import defaultdict


def get_last_complete_month():
    """Return (start_date, end_date, label) for the last complete calendar month"""
    today = date.today()
    first_of_this_month = today.replace(day=1)
    last_month_end = first_of_this_month  # exclusive end = first of this month
    last_month_start = (first_of_this_month - relativedelta(months=1))
    label = last_month_start.strftime("%B %Y")
    return last_month_start.strftime("%Y-%m-%d"), last_month_end.strftime("%Y-%m-%d"), label


def get_euaf_storage_from_cost_explorer(session, start_date, end_date, label):
    """Get storage data from Cost Explorer for the given month"""
    print("Fetching storage data from AWS Cost Explorer...")
    print(f"Period: {label}")
    print("(This may take 30-60 seconds)\n")

    ce_client = session.client('ce', region_name='us-east-1')

    storage_data = defaultdict(lambda: {
        'AccountId': '', 'AccountName': '',
        'S3': 0.0, 'EBS': 0.0, 'RDS': 0.0, 'EFS': 0.0, 'FSx': 0.0
    })

    storage_service_names = [
        'Amazon Simple Storage Service',
        'Amazon Elastic Compute Cloud',
        'Amazon Relational Database Service',
        'Amazon Elastic File System',
        'Amazon FSx'
    ]

    try:
        print("Querying storage usage...")

        results = []
        next_token = None

        while True:
            kwargs = dict(
                TimePeriod={'Start': start_date, 'End': end_date},
                Granularity='MONTHLY',
                Metrics=['UsageQuantity'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'LINKED_ACCOUNT'},
                    {'Type': 'DIMENSION', 'Key': 'USAGE_TYPE'},
                ],
                Filter={
                    'Dimensions': {
                        'Key': 'SERVICE',
                        'Values': storage_service_names
                    }
                }
            )
            if next_token:
                kwargs['NextPageToken'] = next_token

            response = ce_client.get_cost_and_usage(**kwargs)
            results.extend(response['ResultsByTime'])
            next_token = response.get('NextPageToken')
            if not next_token:
                break

        for result in results:
            for group in result['Groups']:
                account_id = group['Keys'][0]
                usage_type = group['Keys'][1]
                amount = float(group['Metrics']['UsageQuantity']['Amount'])

                if amount <= 0:
                    continue

                service_key = None

                if 'TimedStorage' in usage_type:
                    service_key = 'S3'
                elif 'S3' in usage_type and 'ByteHrs' in usage_type:
                    service_key = 'S3'
                    amount = amount / (1024 ** 3) * 730  # bytes·hrs → GB-Month
                elif 'EBS' in usage_type and ('VolumeUsage' in usage_type or 'SnapshotUsage' in usage_type):
                    service_key = 'EBS'
                elif ('RDS' in usage_type or 'Aurora' in usage_type) and 'Storage' in usage_type:
                    service_key = 'RDS'
                elif 'EFS' in usage_type:
                    service_key = 'EFS'
                elif 'FSx' in usage_type:
                    service_key = 'FSx'

                if service_key:
                    storage_data[account_id][service_key] += amount
                    storage_data[account_id]['AccountId'] = account_id

        print(f"✓ Found storage data for {len(storage_data)} accounts\n")

    except Exception as e:
        print(f"\n✗ Error querying Cost Explorer: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    return storage_data


def get_account_names(session, account_ids):
    """Get account names from AWS Organizations"""
    print("Fetching account names from AWS Organizations...")

    org_client = session.client('organizations', region_name='us-east-1')
    account_names = {}

    try:
        paginator = org_client.get_paginator('list_accounts')
        for page in paginator.paginate():
            for account in page['Accounts']:
                if account['Id'] in account_ids:
                    account_names[account['Id']] = account['Name']

        # Fill in any missing
        for account_id in account_ids:
            if account_id not in account_names:
                account_names[account_id] = f"Account-{account_id}"

        print(f"✓ Retrieved {len(account_names)} account names\n")

    except Exception as e:
        print(f"Warning: Could not access AWS Organizations: {str(e)}")
        print("Using account IDs as names\n")
        for account_id in account_ids:
            account_names[account_id] = f"Account-{account_id}"

    return account_names


def filter_euaf_accounts(storage_data, account_names):
    """Filter for EUAF accounts only (name starts with 'euaf')"""
    print("Filtering for EUAF accounts...")

    euaf_data = {}
    for account_id, data in storage_data.items():
        account_name = account_names.get(account_id, f"Account-{account_id}")
        if account_name.lower().startswith('euaf'):
            data['AccountName'] = account_name
            euaf_data[account_id] = data

    print(f"✓ Found {len(euaf_data)} EUAF accounts\n")
    return euaf_data


def generate_excel_report(data, label, filename):
    """Generate Excel report"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        # ── Main data sheet ──────────────────────────────────────────────────
        ws = wb.create_sheet(f"EUAF Storage {label}", 0)

        ws['A1'] = f'EUAF Storage Report - {label} (All Services)'
        ws['A1'].font = Font(bold=True, size=14)
        ws.merge_cells('A1:J1')

        ws['A2'] = 'Storage values in GB-Months'
        ws['A2'].font = Font(italic=True, size=10)
        ws.merge_cells('A2:J2')

        headers = ['Account ID', 'Account Name', 'S3', 'EBS', 'RDS', 'EFS', 'FSx',
                   'Total (GB)', 'Total (TB)', 'Total (PB)']
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        sorted_data = sorted(data.items(), key=lambda x: x[1]['S3'], reverse=True)

        row = 5
        for account_id, account_data in sorted_data:
            ws.cell(row=row, column=1, value=account_id)
            ws.cell(row=row, column=2, value=account_data['AccountName'])
            ws.cell(row=row, column=3, value=round(account_data['S3'], 4))
            ws.cell(row=row, column=4, value=round(account_data['EBS'], 4))
            ws.cell(row=row, column=5, value=round(account_data['RDS'], 4))
            ws.cell(row=row, column=6, value=round(account_data['EFS'], 4))
            ws.cell(row=row, column=7, value=round(account_data['FSx'], 4))
            ws.cell(row=row, column=8, value=f'=SUM(C{row}:G{row})')
            ws.cell(row=row, column=9, value=f'=H{row}/1024')
            ws.cell(row=row, column=10, value=f'=I{row}/1024')
            for col in range(3, 11):
                ws.cell(row=row, column=col).number_format = '#,##0.00'
            row += 1

        col_widths = [15, 40, 18, 12, 12, 12, 12, 15, 15, 15]
        for i, w in enumerate(col_widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        # ── Summary sheet ─────────────────────────────────────────────────────
        ws2 = wb.create_sheet("Summary", 1)

        ws2['A1'] = f'EUAF Storage Summary - {label}'
        ws2['A1'].font = Font(bold=True, size=14)
        ws2.merge_cells('A1:D1')

        for col_idx, header in enumerate(['Service', 'Total (GB)', 'Total (TB)', '% of Total'], 1):
            cell = ws2.cell(row=3, column=col_idx, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")

        services = ['S3', 'EBS', 'RDS', 'EFS', 'FSx']
        for i, service in enumerate(services, 4):
            total = sum(v[service] for v in data.values())
            ws2.cell(row=i, column=1, value=service)
            ws2.cell(row=i, column=2, value=round(total, 4))
            ws2.cell(row=i, column=3, value=f'=B{i}/1024')
            ws2.cell(row=i, column=4, value=f'=B{i}/$B$9')
            ws2.cell(row=i, column=2).number_format = '#,##0.00'
            ws2.cell(row=i, column=3).number_format = '#,##0.00'
            ws2.cell(row=i, column=4).number_format = '0.00%'

        # Total row (row 9 = 4 + 5 services)
        total_row = 4 + len(services)
        ws2.cell(row=total_row, column=1, value='TOTAL').font = Font(bold=True)
        ws2.cell(row=total_row, column=2, value=f'=SUM(B4:B{total_row - 1})')
        ws2.cell(row=total_row, column=3, value=f'=SUM(C4:C{total_row - 1})')
        ws2.cell(row=total_row, column=4, value=f'=SUM(D4:D{total_row - 1})')
        for col in range(1, 5):
            ws2.cell(row=total_row, column=col).font = Font(bold=True)

        ws2.cell(row=total_row + 2, column=1, value='Key Metrics').font = Font(bold=True)
        ws2.cell(row=total_row + 3, column=1, value='Total Accounts:')
        ws2.cell(row=total_row + 3, column=2, value=len(data))
        ws2.cell(row=total_row + 4, column=1, value='Total Storage (PB):')
        ws2.cell(row=total_row + 4, column=2, value=f'=B{total_row}/1024/1024')
        ws2.cell(row=total_row + 4, column=2).number_format = '#,##0.00'

        for i, w in enumerate([25, 18, 15, 15], 1):
            ws2.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        wb.save(filename)
        print(f"✓ Excel report saved: {filename}\n")
        return True

    except Exception as e:
        print(f"\n✗ Error generating Excel report: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    profile = 'billing'
    start_date, end_date, label = get_last_complete_month()
    month_slug = label.replace(' ', '_')  # e.g. "March_2025"
    output_filename = f'EUAF_Storage_Report_{month_slug}.xlsx'
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), output_filename)

    print("=" * 80)
    print(f"EUAF Storage Report Generator - {label}")
    print("=" * 80)
    print(f"Profile : {profile}")
    print(f"Period  : {label}")
    print(f"Services: S3, EBS, RDS, EFS, FSx")
    print(f"Output  : {output_path}")
    print("=" * 80)
    print()

    try:
        session = boto3.Session(profile_name=profile)
        sts = session.client('sts')
        identity = sts.get_caller_identity()
        print(f"✓ Authenticated as: {identity['Arn']}\n")

        storage_data = get_euaf_storage_from_cost_explorer(session, start_date, end_date, label)

        if not storage_data:
            print("✗ No storage data returned from Cost Explorer.")
            sys.exit(1)

        account_names = get_account_names(session, list(storage_data.keys()))
        euaf_data = filter_euaf_accounts(storage_data, account_names)

        if not euaf_data:
            print("✗ No EUAF accounts found after filtering (names must start with 'euaf').")
            sys.exit(1)

        success = generate_excel_report(euaf_data, label, output_path)

        if not success:
            print("✗ Report generation failed.")
            sys.exit(1)

        print(f"Report : {output_path}")
        print(f"Accounts: {len(euaf_data)} EUAF accounts")
        print("\n✓ Audit complete!")

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()