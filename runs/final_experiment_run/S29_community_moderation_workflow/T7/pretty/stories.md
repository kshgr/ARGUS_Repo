## Story 1
As an online community moderator, I want the platform to flag risky posts and comments for review so that potentially harmful content is surfaced quickly.
Acceptance Criteria:
- Given a post or comment matches the platform's risk rules, when it is submitted, then it is marked as flagged for moderator review.
- Given a post or comment does not match the platform's risk rules, when it is submitted, then it is not marked as flagged for moderator review.
- Given a flagged item appears in the moderation queue, when a moderator opens the queue, then the item is displayed with its flagged status.
NFRs:
- Flagging must support high-volume posts and comments without delaying queue availability.

## Story 2
As an online community moderator, I want flagged items to be prioritized by severity so that the most urgent cases are reviewed first.
Acceptance Criteria:
- Given multiple flagged items are in the queue, when the queue is displayed, then the items are ordered by severity priority.
- Given two flagged items have different severity levels, when the queue is refreshed, then the higher severity item appears ahead of the lower severity item.
- Given a flagged item changes severity, when the new severity is applied, then its position in the queue is updated accordingly.
NFRs:
- Severity ranking must be consistent across queue views for the same flagged item.

## Story 3
As an online community moderator, I want to see the context used for a flag so that I can apply policy consistently in nuanced cases.
Acceptance Criteria:
- Given a flagged post or comment is opened, when the moderation view loads, then the context used in the flag is visible to the moderator.
- Given a flagged item includes surrounding discussion or report context, when the moderator reviews the item, then that context is shown alongside the content.
- Given the context for a flagged item is unavailable, when the moderator opens the item, then the absence of context is indicated to the moderator.

## Story 4
As an online community moderator, I want clear escalation rules for ambiguous cases so that edge cases are handled consistently.
Acceptance Criteria:
- Given a flagged item matches an escalation rule for contextual ambiguity, when the moderator reviews the item, then the item can be escalated for further review.
- Given a flagged item does not meet an escalation rule, when the moderator reviews the item, then it is not escalated by default.
- Given an item is escalated, when the action is saved, then the item is marked as escalated in the workflow.
NFRs:
- Escalation rules must be transparent to moderators.

## Story 5
As an online community moderator, I want to record a moderation decision so that the same policy outcome is applied to the item.
Acceptance Criteria:
- Given a moderator reviews a flagged item, when they choose a decision, then the item is saved with that moderation outcome.
- Given a moderation decision is saved, when the item is reopened later, then the saved outcome is visible.
- Given a moderator has not saved a decision, when they leave the item, then no decision is recorded for that item.
NFRs:
- Moderation decisions must be stored reliably to support consistent policy application.

## Story 6
As an online community moderator, I want to filter the queue by report type or content type so that I can focus on the most relevant items.
Acceptance Criteria:
- Given the moderation queue contains multiple items, when the moderator applies a filter by report type, then only matching items are shown.
- Given the moderation queue contains multiple items, when the moderator applies a filter by content type, then only matching items are shown.
- Given a filter is active, when the moderator clears it, then the full queue is shown again.

## Story 7
As an online community moderator, I want to see why an item was flagged so that I can understand the trigger before deciding.
Acceptance Criteria:
- Given an item is flagged, when the moderator opens the item, then the flag reason is displayed.
- Given multiple reasons contributed to the flag, when the moderator reviews the item, then each reason is shown separately.
- Given no flag reason is available, when the moderator opens the item, then the review view indicates that no reason was provided.

## Story 8
As an online community moderator, I want to distinguish auto-flagged items from user-reported items so that I can review them with the right level of trust.
Acceptance Criteria:
- Given an item is flagged by the platform, when it appears in the queue, then its source is shown as platform-flagged.
- Given an item is flagged by a user report, when it appears in the queue, then its source is shown as user-reported.
- Given an item has both sources, when it appears in the queue, then both sources are shown.

## Story 9
As an online community moderator, I want reviewed items to be removed from the active queue so that I can focus on unresolved cases.
Acceptance Criteria:
- Given a flagged item has been reviewed and a decision saved, when the queue refreshes, then the item no longer appears in the active queue.
- Given a reviewed item is reopened from history, when it is viewed, then its previous moderation outcome remains visible.
- Given an item has not been reviewed, when the queue refreshes, then it remains in the active queue.
NFRs:
- Queue updates should reduce moderator overload by removing resolved items promptly.

## Story 10
As an online community moderator, I want policy guidance to reflect current rules so that I can apply evolving policies correctly.
Acceptance Criteria:
- Given a moderation item is opened, when policy guidance is displayed, then the current policy text is shown.
- Given the policy team updates a policy, when a moderator opens a new item after the update, then the updated policy guidance is shown.
- Given an item was reviewed before a policy update, when it is reopened later, then the previously saved moderation outcome remains visible.
NFRs:
- Policy guidance must support evolving rules without changing saved moderation outcomes for already reviewed items.

