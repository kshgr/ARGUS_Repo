## Story 1
As an Asset Reliability Engineer, I want to create an asset record with the required identification and lifecycle fields so that each physical asset can be tracked consistently from the start.
Acceptance Criteria:
- Given a user has entered all required identification and lifecycle fields, when they save the asset record, then the asset is created.
- Given required identification or lifecycle fields are missing, when the user saves the asset record, then the system does not save it and indicates the missing fields.
- Given an asset record has been created, when it is reopened, then the saved identification and lifecycle fields are displayed as stored.
NFRs:
- The asset creation flow should support field use with a simple save-and-return interaction.

## Story 2
As an Asset Reliability Engineer, I want to update an asset's lifecycle status so that operational and governance records stay current.
Acceptance Criteria:
- Given an asset exists, when a user changes its lifecycle status and saves, then the new status is recorded on the asset.
- Given an asset status is updated, when the asset is viewed again, then the latest status is displayed.
- Given a user attempts to save a status update without selecting a valid status, when they save, then the system rejects the update and retains the prior status.
NFRs:
- Status changes should be auditable through the visible asset history.

## Story 3
As an Asset Reliability Engineer, I want to record lifecycle events against an asset so that its history is traceable over time.
Acceptance Criteria:
- Given an asset exists, when a user adds a lifecycle event with its details, then the event is stored against that asset.
- Given an asset has multiple lifecycle events, when the history is opened, then the events are shown in recorded order.
- Given a lifecycle event is saved, when the asset is viewed later, then the event remains associated with that asset.
NFRs:
- Lifecycle event history should remain available even when asset status changes.

## Story 4
As an Asset Reliability Engineer, I want to assign a maintenance schedule to an asset so that upcoming work can be planned reliably.
Acceptance Criteria:
- Given an asset exists, when a maintenance schedule is added, then the schedule is saved against that asset.
- Given a maintenance schedule exists, when the asset is viewed, then the schedule is displayed with the asset.
- Given no maintenance schedule has been assigned, when the asset is opened, then the system shows that no schedule is currently recorded.
NFRs:
- The maintenance schedule view should be easy to read for field and operations teams.

## Story 5
As an Asset Reliability Engineer, I want to view an asset's maintenance history so that I can assess its reliability and trace past work.
Acceptance Criteria:
- Given an asset has recorded maintenance activity, when the maintenance history is opened, then the recorded work items are displayed.
- Given maintenance history exists, when the user opens a specific asset, then the history is linked to that asset only.
- Given no maintenance history exists for an asset, when the history view is opened, then the system shows that no records are available.
NFRs:
- Maintenance history should support quick review during operational decision-making.

## Story 6
As an Asset Reliability Engineer, I want to detect potential duplicate asset records so that I can reduce duplicate entries in the estate.
Acceptance Criteria:
- Given a user is creating or editing an asset, when key identifying details match an existing record, then the system shows the matching asset record(s).
- Given possible duplicates are shown, when the user reviews the results, then the existing records remain unchanged until the user explicitly saves a new or updated record.
- Given no matching records are found, when the user saves the asset, then the asset is created without a duplicate warning.
NFRs:
- Duplicate detection should support clean asset hierarchies by surfacing likely matches clearly.

## Story 7
As an Asset Reliability Engineer, I want to view an asset's lifecycle and maintenance history in one place so that I can understand its lifecycle without searching across records.
Acceptance Criteria:
- Given an asset exists, when the history view is opened, then lifecycle events and maintenance history are shown for that asset.
- Given an asset has multiple history entries, when the view is opened, then the entries are displayed with their recorded dates or order.
- Given the asset history is opened again and no changes have been made, then the same recorded history is shown.
NFRs:
- The history view should be structured for fast inspection of field-relevant information.

## Story 8
As an Asset Reliability Engineer, I want to see an asset's operational and financial information together so that I can work with both site and finance perspectives.
Acceptance Criteria:
- Given an asset exists, when the asset details are opened, then the operational and financial information recorded for that asset are both displayed.
- Given an asset has only some operational or financial fields populated, when the details are viewed, then the system shows the populated fields and indicates which information is not recorded.
- Given the asset details are refreshed after changes, when the page is reloaded, then the current operational and financial information is shown.
NFRs:
- Operational and financial views should remain consistent with the saved asset record.

## Story 9
As an Asset Reliability Engineer, I want to see missing required asset information so that I can identify records that need follow-up.
Acceptance Criteria:
- Given an asset record is incomplete, when the asset list or detail view is opened, then the missing required fields are indicated.
- Given a record is completed, when the asset is viewed again, then the missing-field indicators are no longer shown for those fields.
- Given multiple assets are listed and some records are incomplete, then the incomplete records are distinguishable from complete records.
NFRs:
- Incomplete record indicators should help improve reporting reliability across the estate.

## Story 10
As an Asset Reliability Engineer, I want to view asset information by site so that I can work within mixed site maturity and local operations context.
Acceptance Criteria:
- Given assets exist for multiple sites, when a user filters or opens a site view, then only assets for the selected site are shown.
- Given a site contains assets with different levels of record completeness, when the site view is opened, then the site-specific records retain their saved details and completeness indicators.
- Given the user switches from one site to another, when the new site is selected, then the asset list updates to reflect the new site.
NFRs:
- Site-based views should support practical field use across mixed site maturity.

