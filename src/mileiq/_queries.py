"""GraphQL operation strings, copied verbatim from the packet capture."""

VALIDATE_EMAIL = """mutation ValidateEmail($email: String!) {
  validateEmail(email: $email) {
    code
    error
    suggestion
    validated
    realm
    userExists
    __typename
  }
}"""

LOGIN = """mutation Login($username: String!, $password: String!) {
  login(username: $username, password: $password) {
    code
    token
    type
    refreshToken
    errorMessage
    __typename
  }
}"""

GET_ME = """query getMe {
  me {
    parse_id
    email
    first_name
    last_name
    enabled
    is_premium
    is_verified
    distinct_id
    created_at
    __typename
  }
}"""

GET_USER_DATA = """query getUserData {
  userData {
    id
    mobileAppUsed
    hasRealDrivesTaken
    zendeskJWT
    showGetStartedPage
    distanceUnit
    ratesName
    country
    commonRoutesEnabled
    commonRoutesOptOut
    isAutomaticReportSubmissionEnabled
    defaultVehicle
    sendWeekly
    sendMonthly
    sendOther
    isPromoOptin
    isPremium
    subscriptionType
    createdAt
    purposes { id label category isCustom isHidden __typename }
    vehicles {
      id model make isActive name type year notes
      odometer { year value __typename }
      __typename
    }
    namedLocations {
      name displayName latitude longitude
      namedLocationDetails { id isActive __typename }
      __typename
    }
    __typename
  }
}"""

GET_SUBSCRIPTION_DATA = """query GetSubscriptionData {
  getSubscriptionData {
    paymentService
    status
    type
    amount
    currentAmount
    nextPaymentDate
    endDate
    __typename
  }
}"""

GET_ANALYTICS_OPT_OUT_STATUS = """query GetAnalyticsOptOutStatus {
  analyticsOptOutStatus { optedOut __typename }
}"""

ANALYTICS_OPT_OUT = """mutation AnalyticsOptOut {
  analyticsOptOut { ok __typename }
}"""

GET_CONTACT_TYPES = """query getContactTypes {
  getContactTypes { label __typename }
}"""

GET_CONTACTS = """query getContacts {
  getContacts { id firstName lastName email relationship __typename }
}"""

GET_NOTIFICATIONS = """query GetNotifications {
  getNotifications {
    code email status is_driver is_admin invite_link invited_at
    accepted_at team_name is_team_subscription_expired
    admin { id email is_owner __typename }
    __typename
  }
}"""

DEFAULT_RATE = """query DefaultRate($name: String!, $year: String) {
  defaultRate(name: $name, year: $year) {
    createdAt currency displayName lastUpdated name objectId source units updatedAt year
    values {
      business {
        default ge_3125
        vehicle { automobile automobile_slab_2 motorcycle motorcycle_slab_2 bicycle bicycle_slab_2 __typename }
        __typename
      }
      personal { charity medical moving __typename }
      __typename
    }
    __typename
  }
}"""

SEARCH_SUGGESTIONS = """query SearchSuggestions($query: String!) {
  searchSuggestions(query: $query) {
    locations { isNamed locationId name city hood state country __typename }
    __typename
  }
}"""

GET_DRIVES_SUMMARY = """query getDrivesSummary($startDate: String, $endDate: String, $userMetric: Boolean) {
  drivesSummary(startDate: $startDate, endDate: $endDate, userMetric: $userMetric) {
    distance personalValue businessValue unclassifiedValue __typename
  }
}"""

GET_DRIVES_TOTALS = """query getDrivesTotals($startDate: String, $endDate: String, $purposes: [String], $vehicles: [String], $isFrequent: Boolean, $isWorkHours: Boolean, $isManual: Boolean, $withoutNotes: Boolean, $location: LocationFilter, $search: SearchFilter, $withRoundTripStop: Boolean, $userMetric: Boolean) {
  drivesSummary(startDate: $startDate, endDate: $endDate, purposes: $purposes, vehicles: $vehicles, isFrequent: $isFrequent, isWorkHours: $isWorkHours, withoutNotes: $withoutNotes, isManual: $isManual, location: $location, search: $search, withRoundTripStop: $withRoundTripStop, userMetric: $userMetric) {
    totals { all personal business unclassified __typename }
    __typename
  }
}"""

# AIDEV-NOTE: GET_USER_DRIVES / EDIT_DRIVES are the verbatim query strings from the
# packet capture ([238] / [316] Request files) — copied exactly to remove any doubt
# about field selection vs. the compacted plan text. Server is whitespace-tolerant.
GET_USER_DRIVES = (
    "query getUserDrives($limit: Int, $offset: Int, $startDate: String, $endDate: String, "
    "$categories: [Int], $purposes: [String], $vehicles: [String], $isFrequent: Boolean, "
    "$isWorkHours: Boolean, $withoutNotes: Boolean, $isManual: Boolean, $isReport: Boolean, "
    "$location: LocationFilter, $search: SearchFilter, $withRoutes: Boolean, "
    "$withRoundTripStop: Boolean, $userMetric: Boolean) {\n"
    "  drives(\n"
    "    limit: $limit\n"
    "    offset: $offset\n"
    "    startDate: $startDate\n"
    "    endDate: $endDate\n"
    "    categories: $categories\n"
    "    isReport: $isReport\n"
    "    purposes: $purposes\n"
    "    vehicles: $vehicles\n"
    "    isFrequent: $isFrequent\n"
    "    isWorkHours: $isWorkHours\n"
    "    withoutNotes: $withoutNotes\n"
    "    isManual: $isManual\n"
    "    location: $location\n"
    "    search: $search\n"
    "    withRoutes: $withRoutes\n"
    "    withRoundTripStop: $withRoundTripStop\n"
    "    userMetric: $userMetric\n"
    "  ) {\n"
    "    id\n"
    "    secondId\n"
    "    purpose {\n      id\n      category\n      __typename\n    }\n"
    "    distance\n"
    "    googleDistance\n"
    "    value\n"
    "    parkingFees\n"
    "    tollFees\n"
    "    notes\n"
    "    potentialBusinessValue {\n      default\n      __typename\n    }\n"
    "    potentialPersonalValue {\n      charity\n      medical\n      moving\n      __typename\n    }\n"
    "    startLocation {\n      latitude\n      longitude\n      name\n      displayName\n"
    "      fullAddress\n      isNamed\n      namedLocationDetails {\n        id\n        isActive\n"
    "        __typename\n      }\n      __typename\n    }\n"
    "    startDate\n"
    "    endLocation {\n      latitude\n      longitude\n      name\n      displayName\n"
    "      fullAddress\n      isNamed\n      namedLocationDetails {\n        id\n        isActive\n"
    "        __typename\n      }\n      __typename\n    }\n"
    "    endDate\n"
    "    stopLocation {\n      latitude\n      longitude\n      name\n      displayName\n"
    "      fullAddress\n      isNamed\n      namedLocationDetails {\n        id\n        isActive\n"
    "        __typename\n      }\n      stopDuration\n      __typename\n    }\n"
    "    stopDate\n"
    "    isAutoClassified\n"
    "    isRoundTrip\n"
    "    isRoundTripStop\n"
    "    isJoinedDrive\n"
    "    isAutoClassifiedWorkHours\n"
    "    isAutoClassifiedFrequentDrives\n"
    "    isAutoClassifiedFrequentDrivesOverriden\n"
    "    isReported\n"
    "    timeZoneDiffInHours\n"
    "    roundTripNumber\n"
    "    routeId\n"
    "    routeShouldAutoClassify\n"
    "    routeClassificationsToPrompt\n"
    "    routeClassificationStreak\n"
    "    routeUnclassifiedDriveCount\n"
    "    state\n"
    "    vehicleId\n"
    "    vehicleType\n"
    "    map {\n      startEndUrl\n      startUrl\n      endUrl\n      __typename\n    }\n"
    "    routeWaypoints\n"
    "    __typename\n"
    "  }\n"
    "}"
)

EDIT_DRIVES = (
    "mutation EditDrives($editDrivesInput: [EditDrivesInput]) {\n"
    "  editDrives(editDrivesInput: $editDrivesInput) {\n"
    "    id\n"
    "    purpose {\n      id\n      category\n      __typename\n    }\n"
    "    startLocation {\n      latitude\n      longitude\n      name\n      displayName\n"
    "      isNamed\n      namedLocationDetails {\n        id\n        isActive\n        __typename\n"
    "      }\n      fullAddress\n      __typename\n    }\n"
    "    endLocation {\n      latitude\n      longitude\n      name\n      displayName\n"
    "      isNamed\n      namedLocationDetails {\n        id\n        isActive\n        __typename\n"
    "      }\n      fullAddress\n      __typename\n    }\n"
    "    distance\n"
    "    googleDistance\n"
    "    value\n"
    "    notes\n"
    "    tollFees\n"
    "    parkingFees\n"
    "    routeShouldAutoClassify\n"
    "    routeClassificationsToPrompt\n"
    "    routeClassificationStreak\n"
    "    routeUnclassifiedDriveCount\n"
    "    routeId\n"
    "    vehicleId\n"
    "    map {\n      startEndUrl\n      startUrl\n      endUrl\n      __typename\n    }\n"
    "    __typename\n"
    "  }\n"
    "}"
)
