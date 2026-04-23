## Story 1
As a Career Services Director, I want the portal to match students to internships based on skills and preferences so that students are shown more suitable opportunities.
Acceptance Criteria:
- Given a student profile with listed skills and preferences, When the portal evaluates available internships, Then it shows internships that align with both skills and preferences.
- Given multiple internships are available, When the portal generates matches for a student, Then the matches are ordered by fit relevance.
- Given an internship listing includes required skills and stated preferences, When a student does not meet the required skills, Then the internship is not shown as a recommended match.
- Given a student updates skills or preferences in their profile, When the portal recalculates matches, Then the recommended internships change to reflect the updated profile.
NFRs:
- Matching results should be explainable to users.
- Matching should recalculate after profile changes without requiring manual intervention.

## Story 2
As a Career Services Director, I want the portal to flag students who do not meet employer eligibility criteria so that unsuitable applications are avoided.
Acceptance Criteria:
- Given an internship has strict eligibility criteria, When a student profile does not satisfy those criteria, Then the portal marks the internship as ineligible for that student.
- Given a student is viewing internship recommendations, When an internship is ineligible due to eligibility criteria, Then the portal does not present it as an application option.
- Given a student profile is incomplete, When the portal cannot verify an eligibility requirement, Then the portal flags the requirement as unverified.
- Given an internship has multiple eligibility criteria, When a student satisfies only some criteria, Then the portal identifies the unmet criteria in the matching view.
NFRs:
- Eligibility checks should be consistent across recommendations and application options.
- Eligibility feedback should be clear and easy to understand for students.

## Story 3
As a Career Services Director, I want students to track internship application status in the portal so that progress is visible without manual follow-up.
Acceptance Criteria:
- Given a student submits an internship application, When the submission is completed, Then the application appears in the student's tracker.
- Given an application status changes, When the portal receives the updated status, Then the tracker shows the new status.
- Given a student has multiple applications, When the tracker is opened, Then each application is listed separately with its current status.
- Given an application has not changed status, When the student views the tracker, Then the last known status remains visible.
NFRs:
- Application status updates should be reflected promptly.
- The tracker should support multiple applications without confusion.

## Story 4
As a Career Services Director, I want employers to post internship listings with requirements so that the portal can use accurate criteria for matching.
Acceptance Criteria:
- Given an employer creates an internship listing, When required skills and eligibility criteria are entered, Then the listing stores those requirements with the opportunity.
- Given an employer saves a listing without required information, When the portal validates the entry, Then the missing fields are identified before the listing is published.
- Given a listing is published, When students search or receive matches, Then the listing's requirements are available to the matching logic.
- Given an employer edits a published listing, When the changes are saved, Then the updated requirements replace the previous version.
NFRs:
- Requirement data should be stored reliably and remain available to matching.
- Published listing updates should be reflected in downstream matching behavior.

## Story 5
As a Career Services Director, I want the portal to show why a student was matched to an internship so that match reasoning is transparent.
Acceptance Criteria:
- Given a student is shown a matched internship, When the match details are opened, Then the portal displays the skills and preferences that contributed to the match.
- Given a student is not matched to an internship, When the reason is viewed, Then the portal shows the unmet skills or requirements causing the miss.
- Given an internship is matched using multiple factors, When the reasoning is displayed, Then each contributing factor is listed separately.
- Given a match is recalculated, When the new result is shown, Then the displayed reasoning reflects the latest profile and listing information.
NFRs:
- Match reasoning should be understandable to non-technical users.
- Displayed reasoning should stay in sync with the latest matching data.

## Story 6
As a Career Services Director, I want advisors to review borderline matches so that human judgment is applied where fit is unclear.
Acceptance Criteria:
- Given a student and internship result is borderline, When matching is completed, Then the portal places the case in an advisor review queue.
- Given an advisor opens a borderline case, When the case details are displayed, Then the portal shows the student profile, internship requirements, and match reasoning.
- Given an advisor approves a borderline match, When the decision is saved, Then the match is marked as advisor-approved.
- Given an advisor rejects a borderline match, When the decision is saved, Then the match is removed from the student's recommended opportunities.
NFRs:
- Advisor review should support limited advisor capacity through a manageable queue.
- Advisor decisions should be traceable.

## Story 7
As a Career Services Director, I want the portal to support student profile completion so that incomplete profiles do not block matching entirely.
Acceptance Criteria:
- Given a student profile is missing required information, When the student opens their profile, Then the portal shows the missing fields.
- Given a student submits partial profile information, When the profile is saved, Then the completed fields are retained.
- Given a student profile is incomplete, When matching runs, Then the portal still generates matches using the available profile information.
- Given a student updates a missing profile field, When the profile is saved, Then the portal uses the new information in subsequent matching.
NFRs:
- Partial profile completion should not require data re-entry.
- Matching should continue to function with incomplete profiles.

## Story 8
As a Career Services Director, I want employers to see suitable student candidates so that manual shortlisting is reduced.
Acceptance Criteria:
- Given an employer opens a listing, When candidate recommendations are displayed, Then the portal shows students who match the listing requirements.
- Given a student does not meet a listing's strict eligibility criteria, When candidates are shown to the employer, Then that student is not included in the recommended list.
- Given multiple students match a listing, When the employer views candidates, Then the students are ordered by fit relevance.
- Given a student profile changes, When matching is rerun, Then the employer candidate list reflects the updated fit.
NFRs:
- Employer candidate recommendations should be kept current as profiles change.
- Candidate shortlists should be easy to review.

## Story 9
As a Career Services Director, I want the portal to record advisor interventions on matches so that manual actions are visible and traceable.
Acceptance Criteria:
- Given an advisor reviews a match, When they take an action, Then the portal records the advisor's decision on the match record.
- Given a match has been intervened on, When the record is opened later, Then the advisor action is visible with the match details.
- Given multiple advisor actions occur on the same match, When the record is viewed, Then the portal shows the latest action as the current state.
- Given an advisor does not act on a match, When the match is viewed, Then no intervention record is displayed.
NFRs:
- Advisor actions should be auditable.
- Intervention records should remain linked to the underlying match.

## Story 10
As a Career Services Director, I want the portal to surface application progress for advisors so that limited advisor capacity is focused on students who need help.
Acceptance Criteria:
- Given multiple student applications exist, When an advisor opens the progress view, Then the portal shows each student's current application status.
- Given a student has no status update for an application, When the progress view is shown, Then that application is marked as awaiting update.
- Given an application reaches a new status, When the portal updates the progress view, Then the student's current status changes accordingly.
- Given an advisor filters for students needing attention, When the filter is applied, Then only students with incomplete or stalled application progress are shown.
NFRs:
- Advisor progress views should make it easy to identify students needing attention.
- Status summaries should update consistently across advisor views.

