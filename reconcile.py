import pandas as pd

def reconcile(transactions, settlements):

    # Convert to datetime
    transactions['txn_date'] = pd.to_datetime(transactions['txn_date'])
    settlements['settlement_date'] = pd.to_datetime(settlements['settlement_date'])

    threshold = 1.0  # amount tolerance
    issues = []
    matched_count = 0

    results = []

    for _, txn in transactions.iterrows():
        txn_id = txn['txn_id']
        txn_amount = txn['amount']
        txn_date = txn['txn_date']

        # Find matching settlements
        possible_matches = settlements[
            (settlements['txn_id'] == txn_id)
        ]

        if possible_matches.empty:
            issues.append(["Missing Settlement", txn_id])
            results.append([txn_id, "UNMATCHED"])
            continue

        match_found = False

        for _, setl in possible_matches.iterrows():
            set_amount = setl['amount']
            set_date = setl['settlement_date']

            # Smart Matching Condition
            amount_match = abs(txn_amount - set_amount) <= threshold
            date_match = abs((txn_date - set_date).days) <= 2

            if amount_match and date_match:
                match_found = True
                matched_count += 1

                # Check delay
                if txn_date.month != set_date.month:
                    issues.append(["Next Month Settlement", txn_id])
                    results.append([txn_id, "DELAYED"])
                else:
                    results.append([txn_id, "MATCHED"])
                break

        if not match_found:
            issues.append(["Amount Mismatch", txn_id])
            results.append([txn_id, "MISMATCH"])

    # Duplicate check
    duplicates = transactions[transactions.duplicated(subset=['txn_id'], keep=False)]
    for txn in duplicates['txn_id'].unique():
        issues.append(["Duplicate Transaction", txn])

    # Invalid refund
    invalid_refund = settlements[
        ~settlements['txn_id'].isin(transactions['txn_id'])
    ]
    for _, row in invalid_refund.iterrows():
        issues.append(["Invalid Refund", row['txn_id']])

    issues_df = pd.DataFrame(issues, columns=["Issue Type", "Transaction ID"])
    results_df = pd.DataFrame(results, columns=["Transaction ID", "Status"])

    # Accuracy
    accuracy = (matched_count / len(transactions)) * 100

    return issues_df, results_df, round(accuracy, 2)