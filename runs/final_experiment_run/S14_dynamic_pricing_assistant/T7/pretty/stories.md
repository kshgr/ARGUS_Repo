## Story 1
As a Revenue Optimization Lead, I want the assistant to recommend price changes for SKUs based on demand and stock conditions so that I can protect margin and improve stock efficiency.
Acceptance Criteria:
- Given a SKU with current demand and stock conditions available, When the pricing assistant runs, Then it returns a price change recommendation for that SKU.
- Given multiple SKUs in the catalog, When recommendations are generated, Then each SKU receives its own recommendation based on its demand and stock conditions.
- Given a SKU with no material change in demand or stock conditions, When the assistant evaluates the SKU, Then it returns no price change recommendation or a hold recommendation.
- Given a SKU with low stock and strong demand, When the assistant evaluates the SKU, Then it recommends a price action that reflects the stock pressure.

## Story 2
As a Revenue Optimization Lead, I want the assistant to account for promo calendars when making pricing recommendations so that pricing decisions align with planned promotional activity.
Acceptance Criteria:
- Given a SKU with an upcoming promotion on the promo calendar, When the assistant generates a recommendation, Then it considers the scheduled promotion in the recommendation.
- Given a SKU with no planned promotion, When the assistant generates a recommendation, Then it does not apply promo-calendar effects to that SKU.
- Given a SKU whose demand is influenced by a promotion, When the assistant evaluates the SKU, Then the recommendation reflects that promotional demand context.

## Story 3
As a Revenue Optimization Lead, I want the assistant to limit frequent price swings so that customers are not confused by erratic pricing.
Acceptance Criteria:
- Given a SKU that has recently received a price recommendation, When the assistant evaluates the SKU again without a new material change in conditions, Then it does not propose a conflicting price movement.
- Given repeated recommendation runs for the same SKU under unchanged conditions, When the assistant generates outputs, Then the recommended price direction remains consistent.
- Given a recommended price change that would reverse a prior recent change without new demand or stock signals, When the assistant evaluates the SKU, Then it avoids the reversal.

## Story 4
As a Revenue Optimization Lead, I want the assistant to respect brand perception when recommending prices so that pricing changes do not damage the retailer’s brand.
Acceptance Criteria:
- Given a SKU whose recommended price change would be unusually large, When the assistant generates the recommendation, Then it flags the recommendation for brand review or does not recommend the large change.
- Given a SKU with a small demand shift, When the assistant evaluates the SKU, Then it does not recommend an extreme price movement.
- Given a recommendation that could create a visibly erratic pattern across runs, When the assistant produces the output, Then the recommendation is constrained to avoid erratic behavior.

## Story 5
As a Revenue Optimization Lead, I want the assistant to vary recommendations by inventory depletion risk category so that pricing actions reflect the urgency of stock risk.
Acceptance Criteria:
- Given two SKUs with the same demand conditions but different inventory depletion risk categories, When the assistant generates recommendations, Then the recommended price actions differ according to the risk category.
- Given a SKU in a higher inventory depletion risk category, When the assistant evaluates the SKU, Then the recommendation reflects greater urgency than a lower-risk SKU under similar demand conditions.
- Given a SKU in a lower inventory depletion risk category, When the assistant evaluates the SKU, Then the recommendation is less aggressive than for a higher-risk SKU under similar demand conditions.

## Story 6
As a Revenue Optimization Lead, I want the assistant to provide pricing recommendations across thousands of SKUs so that I can reduce spreadsheet work.
Acceptance Criteria:
- Given a catalog containing many SKUs, When the assistant runs, Then it produces recommendations for the SKUs in the catalog.
- Given a SKU included in the pricing run, When the assistant completes, Then the SKU has a recommendation or an explicit hold outcome.
- Given a pricing run across the catalog, When the assistant completes, Then the output can be reviewed SKU by SKU.

## Story 7
As a Revenue Optimization Lead, I want the assistant to surface recommendations for analyst review rather than execute prices automatically so that I can maintain control over pricing decisions.
Acceptance Criteria:
- Given a generated pricing recommendation, When the assistant completes, Then the recommendation is presented for review rather than applied automatically.
- Given a reviewed recommendation, When the user has not approved it, Then the SKU price remains unchanged.
- Given a recommendation requiring follow-up, When the assistant outputs the result, Then the recommendation is visible with its proposed action.

## Story 8
As a Revenue Optimization Lead, I want the assistant to indicate when a recommendation should require approval so that cross-team dependencies are handled consistently.
Acceptance Criteria:
- Given a recommendation that is outside the normal pattern for the SKU, When the assistant generates the output, Then it marks the recommendation as needing approval.
- Given a recommendation that does not need approval, When the assistant generates the output, Then it is not marked as requiring approval.
- Given an approved recommendation, When the recommendation is reviewed, Then the approval status is visible alongside the proposed price action.

## Story 9
As a Revenue Optimization Lead, I want the assistant to show the reasons behind each price recommendation so that I can make commercial and analytical decisions quickly.
Acceptance Criteria:
- Given a price recommendation for a SKU, When the assistant presents the result, Then it includes the demand and stock conditions that influenced the recommendation.
- Given a recommendation influenced by a promotion, When the assistant presents the result, Then the promo calendar influence is shown.
- Given a recommendation influenced by inventory depletion risk, When the assistant presents the result, Then the inventory risk category is shown.

## Story 10
As a Revenue Optimization Lead, I want the assistant to avoid recommendations that conflict with known promotional timing so that pricing and marketing plans stay aligned.
Acceptance Criteria:
- Given a SKU with a scheduled promotion, When the assistant evaluates the SKU, Then it does not recommend a price action that conflicts with the promotional timing.
- Given a SKU without a scheduled promotion, When the assistant evaluates the SKU, Then it does not apply promotional timing constraints to the recommendation.
- Given a recommendation affected by the promo calendar, When the assistant outputs the result, Then the recommendation reflects the planned promotional timing.

