## Story 1
As a Grants Program Director, I want to review grant applications against program criteria so that I can assess each submission consistently.
Acceptance Criteria:
- Given a submitted grant application and defined program criteria, when I open the application review view, then I can see the application content alongside the criteria to be assessed.
- Given an application review in progress, when I enter a score or assessment for a criterion, then the system saves that criterion assessment to the application record.
- Given an application with multiple criteria assessed, when I return to the review later, then the previously entered criterion assessments are displayed.
- Given an application review, when a criterion assessment is updated, then the system records the updated value for that criterion.

## Story 2
As a Grants Program Director, I want reviewers to provide qualitative justification alongside criterion scores so that program criteria can reflect both numeric and expert assessment.
Acceptance Criteria:
- Given a criterion that requires qualitative judgment, when a reviewer assesses it, then the reviewer can enter a text justification with the assessment.
- Given a criterion assessment with qualitative notes, when the review is saved, then the notes are stored with that criterion assessment.
- Given an existing application review, when I open the criterion assessment, then I can see the qualitative notes that were previously entered.
- Given a saved criterion assessment, when it is displayed, then the score and qualitative justification are shown together.

## Story 3
As a Grants Program Director, I want the system to flag possible duplicate grant applications so that I can reduce the risk of awarding the same project twice.
Acceptance Criteria:
- Given a newly submitted application and existing applications in the round, when the system detects a likely match, then it flags the application as a possible duplicate.
- Given a flagged possible duplicate, when I open the application, then I can see which existing application or applications were matched.
- Given an application that has been flagged as a possible duplicate, when a reviewer continues the review, then the duplicate flag remains visible on the application.
- Given a possible duplicate flag, when the application is reviewed later, then the flag status is retained in the application record.

## Story 4
As a Grants Program Director, I want to review duplicate flags before allocation decisions so that I can avoid overlapping awards.
Acceptance Criteria:
- Given an application that is flagged as a possible duplicate, when I open the allocation workflow, then the duplicate flag is shown before a final decision is made.
- Given a possible duplicate application, when I inspect the matched applications, then I can view the reason it was flagged.
- Given a possible duplicate flag on an application, when I proceed to final allocation review, then the application remains identifiable as a potential duplicate.
- Given a final allocation decision for a flagged application, when the decision is saved, then the decision record includes the duplicate flag status.

## Story 5
As a Grants Program Director, I want to record conflicts of interest for reviewers so that conflicted reviewers do not influence grant decisions.
Acceptance Criteria:
- Given a reviewer assigned to an application, when I mark a conflict of interest, then the reviewer is recorded as conflicted for that application.
- Given a reviewer marked as conflicted, when the application review list is displayed, then the reviewer is shown with conflict status.
- Given a conflicted reviewer on an application, when review actions are performed, then the conflicted reviewer’s participation is visible in the application record.
- Given a conflict of interest record, when I view the application audit trail, then the conflict entry is included.

## Story 6
As a Grants Program Director, I want to capture panel decisions so that final allocations reflect the review panel's outcome.
Acceptance Criteria:
- Given completed application reviews, when the panel records a decision, then the decision is saved against the application.
- Given a saved panel decision, when I reopen the application, then the decision is displayed.
- Given a panel decision, when it is updated, then the previous decision is replaced in the application record.
- Given an application with a panel decision, when I view the decision history, then the saved decision entry is present.

## Story 7
As a Grants Program Director, I want to see reviewer scoring differences so that I can identify where panel disagreement exists.
Acceptance Criteria:
- Given multiple reviewers have scored the same application, when I open the review summary, then I can see each reviewer’s score for each criterion.
- Given differing reviewer scores on a criterion, when I view the application summary, then the score difference is visible.
- Given a completed panel review, when the application summary is displayed, then the reviewer scores remain tied to the corresponding reviewers.
- Given a scoring summary, when scores are edited by a reviewer, then the summary reflects the revised score values.

## Story 8
As a Grants Program Director, I want an auditable history of review and allocation actions so that awards can be defended publicly.
Acceptance Criteria:
- Given an application review or allocation action, when the action is saved, then the system records the action in an audit trail.
- Given an audit trail for an application, when I open it, then I can see the sequence of review and allocation actions.
- Given a recorded action in the audit trail, when I inspect the entry, then the actor and timestamp are displayed.
- Given an application with changes to scores or decisions, when I view the audit trail, then the changed values are included in the record.

## Story 9
As a Grants Program Director, I want to generate allocation records for awarded grants so that finance teams can process approved awards.
Acceptance Criteria:
- Given an application has been awarded, when I generate the allocation record, then the award is saved as an allocation record.
- Given an allocation record, when I open it, then the awarded application and award decision are shown.
- Given a finalized allocation record, when it is viewed again, then the record remains linked to the original application.
- Given an allocation record for an awarded grant, when I review the record, then the approved award information is present.

## Story 10
As a Grants Program Director, I want to view application scoring summaries so that I can compare submissions during a funding round.
Acceptance Criteria:
- Given multiple applications in a funding round, when I open the scoring summary, then I can see each application’s criterion scores.
- Given an application scoring summary, when it is displayed, then the overall score and criterion-level scores are shown.
- Given a list of applications, when scores change, then the summary reflects the updated scores.
- Given a scoring summary view, when I select an application, then I can open that application’s detailed scoring record.

