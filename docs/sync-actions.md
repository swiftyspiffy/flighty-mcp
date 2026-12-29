All changes require writes. See [permission settings](usage.md#writes) for additional requirements.

Deleting a When to Leave plan also requires destructive writes.

| Action | Tag | Access | Payload schema |
| --- | --- | --- | --- |
| `addEmailContactAction` | 2 | Write + Account | `SyncChangeRequestProto.AddEmailContactAction` |
| `airlineSearchFeedbackAction` | 3 | Write | `SyncChangeRequestProto.AirlineSearchFeedbackAction` |
| `airportSearchFeedbackAction` | 4 | Write | `SyncChangeRequestProto.AirportSearchFeedbackAction` |
| `connectedFriendPushSettingChangeAction` | 5 | Write | `SyncChangeRequestProto.ConnectedFriendPushSettingChangeAction` |
| `connectedFriendRelationshipChangeAction` | 6 | Write + Social | `SyncChangeRequestProto.ConnectedFriendRelationshipChangeAction` |
| `connectedFriendRelationshipHideChangeAction` | 7 | Write + Social | `SyncChangeRequestProto.ConnectedFriendRelationshipHideChangeAction` |
| `deviceChangeAction` | 8 | Write + Account | `SyncChangeRequestProto.DeviceChangeAction` |
| `emailForwardingAddAction` | 9 | Write + Account | `SyncChangeRequestProto.EmailForwardingAddAction` |
| `emailForwardingRemoveAction` | 10 | Write + Account + Destructive | `SyncChangeRequestProto.EmailForwardingRemoveAction` |
| `flightDeleteAction` | 11 | Write + Destructive | `SyncChangeRequestProto.FlightDeleteAction` |
| `flightArchiveAction` | 12 | Write | `SyncChangeRequestProto.FlightArchiveAction` |
| `flightUnarchiveAction` | 13 | Write | `SyncChangeRequestProto.FlightUnarchiveAction` |
| `flightSetMineAction` | 14 | Write | `SyncChangeRequestProto.FlightSetMineAction` |
| `flightUnsetMineAction` | 15 | Write | `SyncChangeRequestProto.FlightUnsetMineAction` |
| `flightFeedbackReportAction` | 16 | Write | `SyncChangeRequestProto.FlightFeedbackReportAction` |
| `flightSearchFeedbackChangeAction` | 17 | Write | `SyncChangeRequestProto.FlightSearchFeedbackChangeAction` |
| `howDidYouHearAboutUsSurveyAnswerAction` | 18 | Write | `SyncChangeRequestProto.HowDidYouHearAboutUsSurveyAnswerAction` |
| `metricKitRawReportAction` | 19 | Write + Telemetry | `SyncChangeRequestProto.MetricKitRawReportAction` |
| `profileUpdateDetailsAction` | 20 | Write + Account | `SyncChangeRequestProto.ProfileUpdateDetailsAction` |
| `profileUploadAvatarAction` | 21 | Write + Account | `SyncChangeRequestProto.ProfileUploadAvatarAction` |
| `editPushSettingChangeAction` | 22 | Write + Account | `SyncChangeRequestProto.EditPushSettingChangeAction` |
| `singleFriendsFlightPushSettingChangeAction` | 23 | Write | `SyncChangeRequestProto.SingleFriendsFlightPushSettingChangeAction` |
| `ticketInfoAction` | 24 | Write | `SyncChangeRequestProto.TicketInfoAction` |
| `deleteTripitAccountAction` | 25 | Write + Account + Destructive | `SyncChangeRequestProto.DeleteTripitAccountAction` |
| `liveActivitySettingsChangeAction` | 26 | Write + Account | `SyncChangeRequestProto.LiveActivitySettingsChangeAction` |
| `liveActivityPerFlightChangeAction` | 27 | Write | `SyncChangeRequestProto.LiveActivityPerFlightChangeAction` |
| `userTimeBasedPromotionChangeAction` | 28 | Write + Account | `SyncChangeRequestProto.UserTimeBasedPromotionChangeAction` |
| `flightDeleteBulkChangeAction` | 29 | Write + Destructive | `SyncChangeRequestProto.FlightDeleteBulkChangeAction` |
| `userLocationUploadChangeAction` | 30 | Write + Account | `SyncChangeRequestProto.UserLocationUploadChangeAction` |
| `userFlightNoteUploadChangeAction` | 31 | Write | `SyncChangeRequestProto.UserFlightNoteUploadChangeAction` |
| `aircraftTypeSearchFeedbackAction` | 32 | Write | `SyncChangeRequestProto.AircraftTypeSearchFeedbackAction` |
| `manualFlightChangeAction` | 33 | Write | `SyncChangeRequestProto.ManualFlightChangeAction` |
| `deleteManualFlightAction` | 34 | Write + Destructive | `SyncChangeRequestProto.DeleteManualFlightAction` |
| `resendVerificationEmail` | 35 | Write + Account | `SyncChangeRequestProto.ResendVerificationEmail` |
| `metricKitCompressedReportAction` | 36 | Write + Telemetry | `SyncChangeRequestProto.MetricKitCompressedReportAction` |
| `reportCalendarEventAction` | 37 | Write + Account | `SyncChangeRequestProto.ReportCalendarEventAction` |
| `createFavoriteAirportAction` | 38 | Write | `SyncChangeRequestProto.CreateFavoriteAirportAction` |
| `updateFavoriteAirportAction` | 39 | Write | `SyncChangeRequestProto.UpdateFavoriteAirportAction` |
| `deleteFavoriteAirportAction` | 40 | Write + Destructive | `SyncChangeRequestProto.DeleteFavoriteAirportAction` |
| `connectedFriendRelationshipRevokeChangeAction` | 41 | Write + Social + Destructive | `SyncChangeRequestProto.ConnectedFriendRelationshipRevokeChangeAction` |
| `connectedFriendRelationshipPermissionTierChangeAction` | 42 | Write + Social | `SyncChangeRequestProto.ConnectedFriendRelationshipPermissionTierChangeAction` |
| `userDetailsUpdateAction` | 43 | Write + Account | `SyncChangeRequestProto.UserDetailsUpdateAction` |
| `connectionStepsFeedbackAction` | 44 | Write | `SyncChangeRequestProto.ConnectionStepsFeedbackAction` |
| `profileRemoveAvatarAction` | 45 | Write + Account + Destructive | `SyncChangeRequestProto.ProfileRemoveAvatarAction` |
| `whenToLeavePlanChangeAction` | 46 | Write | `SyncChangeRequestProto.WhenToLeavePlanChangeAction` |
| `passportSharedAction` | 47 | Write + Account | `SyncChangeRequestProto.PassportSharedAction` |
| `inFlightConnectivityReportAction` | 48 | Write + Telemetry | `SyncChangeRequestProto.InFlightConnectivityReportAction` |
| `connectedFriendPushSettingResetAction` | 50 | Write | `SyncChangeRequestProto.ConnectedFriendPushSettingResetAction` |
| `connectedFriendLiveActivitySettingResetAction` | 51 | Write | `SyncChangeRequestProto.ConnectedFriendLiveActivitySettingResetAction` |
| `connectedFriendLiveActivitySettingChangeAction` | 53 | Write | `SyncChangeRequestProto.ConnectedFriendLiveActivitySettingChangeAction` |
