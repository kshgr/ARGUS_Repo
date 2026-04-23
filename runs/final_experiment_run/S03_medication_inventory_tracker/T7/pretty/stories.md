## Story 1
As a Pharmacy Operations Manager, I want to view medication stock levels by site so that I can identify surplus and shortage risk across the network.
Acceptance Criteria:
- Given a medication has stock records at multiple sites, when I open the inventory view, then I can see the stock level for each site.
- Given a site has no stock for a medication, when I view that medication, then the site is shown with zero stock or no stock recorded.
- Given I filter by a specific medication, when the results load, then only stock records for that medication are displayed.
- Given I review the inventory view, then site-level stock information is visible without needing to open a separate record.
NFRs:
- The stock view shall present site-level information clearly enough to support operational review.

## Story 2
As a Pharmacy Operations Manager, I want to see medications that are nearing expiration so that I can reduce wastage from expiry.
Acceptance Criteria:
- Given a medication record includes an expiration date, when the medication appears in the soon-to-expire list, then the expiration date is visible.
- Given a medication has not met the soon-to-expire condition, when I review the expiry list, then it is not shown as soon to expire.
- Given I open a medication marked as soon to expire, when I review its details, then I can see the site associated with that stock.
- Given inventory is refreshed and expiration dates are updated, then the soon-to-expire status reflects the latest stored date.
NFRs:
- Expiration dates shall be tracked and displayed accurately.

## Story 3
As a Pharmacy Operations Manager, I want to identify shortage risk across sites so that I can prevent stockouts before they occur.
Acceptance Criteria:
- Given current stock and usage information are available, when shortage risk is calculated, then the medication is flagged at the relevant site or sites.
- Given a medication is not at shortage risk, when I review the risk list, then it is not flagged as a shortage risk.
- Given shortage risk is shown, when I open the medication details, then I can see which site or sites are affected.
- Given inventory levels change and the shortage risk view is refreshed, then the risk status updates to match the latest stock position.
NFRs:
- Shortage risk indicators shall be based on visible inventory information.

## Story 4
As a Pharmacy Operations Manager, I want to see transfer recommendations between sites so that I can rebalance stock across the care network.
Acceptance Criteria:
- Given one site has surplus stock and another site has shortage risk, when recommendations are generated, then a transfer recommendation is shown between the sites.
- Given a medication is protected as emergency stock, when I review transfer recommendations, then protected stock is not proposed for transfer.
- Given a transfer recommendation is displayed, when I open it, then the source site, destination site, and medication are shown.
- Given a medication has no suitable transfer opportunity, when I review recommendations, then no transfer recommendation is shown for that medication.
NFRs:
- Recommendations shall clearly distinguish advisory actions from completed inventory changes.

## Story 5
As a Pharmacy Operations Manager, I want to see reorder recommendations for at-risk medications so that I can replenish stock proactively.
Acceptance Criteria:
- Given a medication is at shortage risk and cannot be covered by transfer, when I review recommendations, then a reorder action is shown.
- Given a medication is adequately stocked, when I review reorder recommendations, then it is not shown as needing reorder.
- Given a reorder action is displayed, when I open it, then the medication and site are identified.
- Given inventory changes and recommendations are refreshed, then the reorder status reflects the latest stock position.
NFRs:
- Reorder recommendations shall support conservative decision making.

## Story 6
As a Pharmacy Operations Manager, I want to review controlled drug stock separately so that I can apply stricter handling rules.
Acceptance Criteria:
- Given a medication is marked as a controlled drug, when I open its inventory record, then it is identified as controlled.
- Given I filter the inventory by controlled drugs, when the list loads, then only controlled drug records are shown.
- Given a controlled drug has stock at a site, when I view the site record, then the controlled drug status remains visible.
- Given a medication is not marked as controlled, when I review the controlled drug list, then it is not included.
NFRs:
- Controlled drug status shall be visible wherever the medication stock record is displayed.

## Story 7
As a Pharmacy Operations Manager, I want to initiate inter-site transfers from a recommended action so that stock can move only with approval.
Acceptance Criteria:
- Given a transfer recommendation exists, when I initiate the transfer, then the transfer enters a pending approval state.
- Given a transfer is pending approval, when I view the transfer record, then no stock has yet moved between sites.
- Given a transfer has not been approved, when I inspect the destination site stock, then the stock level does not reflect the transfer.
- Given a transfer is approved, when the transfer is completed, then the stock is updated at both the source and destination sites.
NFRs:
- Inter-site transfers shall require approval before stock is moved.

## Story 8
As a Pharmacy Operations Manager, I want emergency stock to be marked and protected so that critical reserves are not used for routine balancing.
Acceptance Criteria:
- Given a medication quantity is designated as emergency stock, when I view the inventory record, then the protected quantity is shown as emergency stock.
- Given a transfer or reorder recommendation is generated, when emergency stock exists, then the protected quantity is excluded from the action.
- Given a site has only emergency stock for a medication, when I review shortage and transfer options, then the emergency reserve is not treated as available routine stock.
- Given emergency stock is updated, when the inventory view refreshes, then the protected quantity reflects the latest saved value.
NFRs:
- Emergency stock shall be protected from routine transfer recommendations.

## Story 9
As a Pharmacy Operations Manager, I want to filter inventory by site and medication type so that I can focus on the stock I am managing.
Acceptance Criteria:
- Given multiple sites are available, when I select one site, then the inventory view shows only that site’s stock.
- Given medication types are available, when I select a type, then the inventory view shows only medications of that type.
- Given both a site and a medication type are selected, when the view refreshes, then only records matching both filters are displayed.
- Given I clear all filters, when the view refreshes, then the full inventory list is shown again.
NFRs:
- Filtering shall preserve accurate site and medication context in the displayed results.

## Story 10
As a Pharmacy Operations Manager, I want to view the reason a medication was flagged so that I can make a data-driven and compliance-conscious decision.
Acceptance Criteria:
- Given a medication is flagged for expiry, shortage risk, or transfer, when I open the flag details, then the flag reason is displayed.
- Given a medication has multiple flags, when I review its details, then each flag reason is shown separately.
- Given a medication is not flagged, when I open its record, then no flag reason is displayed.
- Given the inventory status changes and the record is refreshed, then the displayed flag reason matches the latest status.
NFRs:
- Flag explanations shall be visible and understandable without requiring external interpretation.

