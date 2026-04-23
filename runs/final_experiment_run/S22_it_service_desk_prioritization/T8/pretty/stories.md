## Story 1
As an ITSM process owner, I want incoming tickets to be classified into a ticket category so that they can be routed consistently.
Acceptance Criteria:
- Given a new ticket is submitted through email, chat, or a form, when the ticket is processed, then the ticket is assigned a ticket category.
- Given a ticket description is inconsistent, when the classifier processes the ticket, then the ticket still has a category value recorded.
- Given a ticket has already been classified, when a service desk agent views the ticket, then the assigned category is displayed on the ticket.
- Given a ticket is updated with new details, when the updated ticket is reprocessed, then the category is updated to reflect the new information.

## Story 2
As an ITSM process owner, I want tickets to be prioritized using urgency and business impact so that higher-risk tickets are handled first.
Acceptance Criteria:
- Given a ticket has an urgency value and a business impact value, when priority is calculated, then the ticket is assigned a priority.
- Given a ticket is submitted and business impact is unclear, when the ticket is processed, then the ticket can still be prioritized using the available information.
- Given two tickets have different urgency and business impact values, when priority is calculated, then the resulting priorities follow the configured prioritization logic.
- Given a ticket priority is displayed to a service desk agent, when the agent opens the ticket, then the urgency and business impact values used for prioritization are visible.

## Story 3
As a service desk agent, I want tickets to be routed to the appropriate resolver group so that tickets reach the right team without manual triage.
Acceptance Criteria:
- Given a ticket has a category, when routing runs, then the ticket is assigned to a resolver group.
- Given a ticket is submitted through any supported intake channel, when routing runs, then the routing outcome is available on the ticket.
- Given a ticket is assigned to a resolver group, when a resolver team opens the ticket queue, then the ticket appears in that resolver group's queue.
- Given a ticket is reclassified, when routing runs again, then the assigned resolver group can change to match the updated classification.

## Story 4
As a service desk agent, I want the system to flag overlapping resolver group ownership on a ticket so that I can identify routing conflicts quickly.
Acceptance Criteria:
- Given a ticket matches more than one resolver group ownership area, when routing is attempted, then the ticket is flagged as having overlapping ownership.
- Given a ticket is flagged as having overlapping ownership, when a service desk agent opens the ticket, then the conflicting ownership is visible.
- Given a ticket has overlapping ownership, when the ticket is routed, then the ticket remains available for an ownership decision before final assignment.
- Given overlapping ownership is resolved, when the ticket is rerouted, then the ticket is assigned to one resolver group.

## Story 5
As an ITSM process owner, I want tickets with unclear business impact to remain identifiable so that they can be reviewed without blocking intake.
Acceptance Criteria:
- Given a ticket is submitted without clear business impact, when the ticket is processed, then the ticket is marked as having unclear business impact.
- Given a ticket is marked as having unclear business impact, when a service desk agent views the ticket, then the impact status is visible.
- Given a ticket with unclear business impact is later updated, when business impact becomes clear, then the unclear status can be removed.
- Given a ticket has unclear business impact, when prioritization runs, then the ticket still receives a priority outcome.

## Story 6
As an ITSM process owner, I want the system to record ticket routing decisions so that misroutes can be analyzed and reduced.
Acceptance Criteria:
- Given a ticket is assigned to a resolver group, when the assignment is made, then the routing decision is stored with the ticket.
- Given a ticket is reassigned, when the reassignment occurs, then the previous and new resolver group assignments are retained in the ticket history.
- Given a ticket is viewed by an ITSM manager, when the history is opened, then the routing changes are visible.
- Given a ticket is routed incorrectly and then corrected, when the ticket history is reviewed, then the misroute and correction are both traceable.

## Story 7
As a service desk agent, I want the ticket priority and routing outcome to be visible on the ticket so that I can handle it according to its assigned status.
Acceptance Criteria:
- Given a ticket has been prioritized, when the ticket is opened, then the priority is displayed.
- Given a ticket has been routed, when the ticket is opened, then the assigned resolver group is displayed.
- Given a ticket has not yet been prioritized, when the ticket is opened, then the ticket shows that prioritization is pending.
- Given a ticket has not yet been routed, when the ticket is opened, then the ticket shows that routing is pending.

## Story 8
As an ITSM process owner, I want SLA breach risk to be visible on tickets so that urgent follow-up can be applied before trust is damaged.
Acceptance Criteria:
- Given a ticket is approaching its SLA due time, when the ticket is evaluated, then the ticket shows an SLA risk indicator.
- Given a ticket already has an SLA breach, when the ticket is viewed, then the breach status is visible.
- Given a ticket's priority changes, when SLA risk is recalculated, then the SLA risk indicator can change.
- Given a service desk agent opens a ticket with SLA risk, when the ticket is displayed, then the SLA risk is visible on the ticket.

## Story 9
As an ITSM process owner, I want the system to determine ticket priority rather than allowing end users to set it so that prioritization stays consistent.
Acceptance Criteria:
- Given an employee submits a ticket, when the ticket is created, then the system determines the priority from the prioritization logic.
- Given a ticket is created, when the employee views the submitted ticket, then the priority shown matches the system-assigned priority.
- Given a ticket is processed by the service desk, when the priority is reviewed, then it can be changed only through the prioritization logic and not by arbitrary user entry.
- Given a ticket is submitted through email, chat, or a form, when priority is assigned, then the same prioritization logic is used for each intake channel.

## Story 10
As an ITSM process owner, I want tickets to support multiple intake channels so that employees can submit incidents and requests through their preferred channel.
Acceptance Criteria:
- Given an employee submits a ticket by email, when the ticket is created, then the ticket enters the service desk queue.
- Given an employee submits a ticket by chat, when the ticket is created, then the ticket enters the service desk queue.
- Given an employee submits a ticket through a form, when the ticket is created, then the ticket enters the service desk queue.

