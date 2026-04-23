## Story 1
As a Supply Chain Compliance Officer, I want to monitor shipment temperature conditions in near real time so that I can detect potential cold-chain risks quickly.
Acceptance Criteria:
- Given an active shipment, when sensor readings are received, then the shipment view shows the latest received temperature reading and its sensor reading timestamp.
- Given a shipment with incoming readings, when a new reading arrives, then the monitoring view updates without requiring a manual refresh.
- Given a shipment with no new reading yet, when the shipment is viewed, then the most recent received reading remains visible with its recorded time.
- Given a shipment with delayed readings, when the latest reading is displayed, then the record shows both sensor reading time and arrival time.
NFRs:
- The monitoring view should support near real-time updates for shipment readings.

## Story 2
As a Supply Chain Compliance Officer, I want the platform to flag temperature excursions by severity so that I can prioritize intervention appropriately.
Acceptance Criteria:
- Given a shipment temperature reading crosses an excursion condition, when the reading is processed, then the shipment is marked with an excursion status.
- Given different excursion severity levels are configured, when a reading matches a severity level, then the alert is labeled with that severity level.
- Given a shipment has no excursion, when it is viewed, then no excursion status is shown.
- Given an excursion is recorded, when the shipment is reviewed later, then the excursion severity remains visible in the shipment record.
NFRs:
- Excursion status should be retained in the shipment record for compliance review.

## Story 3
As a Supply Chain Compliance Officer, I want alerts to include shipment context so that I can decide whether intervention is needed.
Acceptance Criteria:
- Given an excursion alert is generated, when the alert is displayed, then it includes the shipment identifier.
- Given an excursion alert is generated, when the alert is displayed, then it includes the shipment status or other shipment context available to the platform.
- Given multiple alerts are visible, when I review one alert, then I can distinguish it from other shipments' alerts by its shipment context.
- Given a shipment has an alert history, when I open the shipment record, then the alert is shown with the context captured at the time of the alert.

## Story 4
As a Supply Chain Compliance Officer, I want to review a complete audit trail for each shipment so that I can support compliance investigations.
Acceptance Criteria:
- Given a shipment record exists, when I open the audit trail, then I can see recorded temperature readings and excursion events for that shipment.
- Given an audit trail entry exists, when it is displayed, then it shows the time the event was recorded.
- Given an audit trail entry exists, when it is displayed, then it shows the event type or action that was recorded.
- Given shipment monitoring activity occurs, when the shipment is later reviewed, then the audit trail contains the monitoring history for that shipment.
NFRs:
- Audit trail records should be preserved for compliance review.

## Story 5
As a Supply Chain Compliance Officer, I want late sensor readings to be recorded with their arrival timing so that I can interpret shipment conditions accurately.
Acceptance Criteria:
- Given a sensor reading arrives late, when it is saved, then the record shows the sensor reading time and the arrival time.
- Given a late reading is associated with a shipment, when the shipment is reviewed, then the reading is marked as delayed.
- Given a delayed reading is stored, when an audit trail is viewed, then the delayed reading entry remains visible.
- Given a reading arrives after newer readings, when it is processed, then the platform retains its original sensor reading time rather than replacing it with the arrival time.

## Story 6
As a Supply Chain Compliance Officer, I want shipment records to keep sensor readings and alerts together so that I can avoid fragmented compliance evidence.
Acceptance Criteria:
- Given a shipment has received readings, when the shipment record is opened, then the readings are accessible from the same shipment view.
- Given a shipment has generated alerts, when the shipment record is opened, then the alerts are accessible from the same shipment view.
- Given a shipment record contains both readings and alerts, when I review the shipment, then I can trace which alert corresponds to which recorded reading.
- Given a shipment record is reviewed for compliance, when the record is accessed, then readings and alerts are presented as part of the same shipment history.

## Story 7
As a Supply Chain Compliance Officer, I want to see shipment condition history over time so that I can identify patterns that may lead to spoilage.
Acceptance Criteria:
- Given a shipment has multiple temperature readings, when I view its history, then the readings are shown in chronological order.
- Given a shipment has one or more excursions, when I view its history, then the excursion points are visible alongside the readings.
- Given a shipment history is opened, when I inspect the timeline, then I can distinguish normal readings from excursion readings.
- Given historical monitoring data exists, when the shipment is reviewed later, then the full condition history remains available.

## Story 8
As a Supply Chain Compliance Officer, I want to review monitoring records by shipment so that I can support cross-border traceability.
Acceptance Criteria:
- Given a shipment record exists, when I search or open it, then the shipment can be identified by its shipment identifier.
- Given a shipment is associated with a monitoring record, when I review the record, then I can see the shipment-specific temperature and alert history.
- Given a shipment crosses handling points, when its record is viewed, then the shipment history remains associated with the same shipment identifier.
- Given a compliance review is performed, when the shipment record is accessed, then the monitoring evidence is available in one place for that shipment.

## Story 9
As a Supply Chain Compliance Officer, I want to distinguish excursion severity levels in the alert list so that I can focus on the most urgent cases.
Acceptance Criteria:
- Given multiple alerts exist, when I view the alert list, then each excursion alert displays its severity level.
- Given a severe excursion and a lower-severity excursion are both present, when I view the alert list, then they are distinguishable by severity.
- Given an alert has been acknowledged or reviewed, when it remains in the list, then its severity label is still visible.
- Given an alert list is opened, when no excursion alerts are present, then no severity labels are shown.

## Story 10
As a Supply Chain Compliance Officer, I want shipment monitoring records to remain available for later compliance review so that I can produce audit-ready evidence.
Acceptance Criteria:
- Given shipment monitoring activity has occurred, when I revisit the shipment later, then the monitoring record is still available.
- Given an excursion was previously recorded, when the shipment is reviewed later, then the excursion entry is still present.
- Given a shipment audit review is opened, when historical records are accessed, then past temperature readings remain visible.
- Given a shipment record has been preserved, when the record is viewed, then its audit trail entries are unchanged from what was previously recorded.
NFRs:
- Monitoring records must be durable enough to support compliance review.

