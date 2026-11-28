{
  "milestone": "M23",
  "synthetic": true,
  "actual_rollout_authorized": false,
  "copilot_gate_required_for_pilot_waves": true,
  "waves": [
    {
      "id": "M23-WAVE-0",
      "name": "Foundation remediation",
      "depends_on": [],
      "user_cohort": "Platform and IG",
      "acceptance_criteria": [
        "Identity and endpoint baselines"
      ]
    },
    {
      "id": "M23-WAVE-1",
      "name": "Pilot preparation",
      "depends_on": [
        "M23-WAVE-0"
      ],
      "acceptance_criteria": [
        "Training plan",
        "Measurement plan"
      ]
    },
    {
      "id": "M23-WAVE-2",
      "name": "Controlled productivity pilot",
      "depends_on": [
        "M23-WAVE-1"
      ],
      "requires_copilot_gate": true
    },
    {
      "id": "M23-WAVE-3",
      "name": "Business process pilot",
      "depends_on": [
        "M23-WAVE-2"
      ]
    },
    {
      "id": "M23-WAVE-4",
      "name": "Agentic AI pilot",
      "depends_on": [
        "M23-WAVE-3",
        "M23-WAVE-2"
      ]
    },
    {
      "id": "M23-WAVE-5",
      "name": "Operational expansion",
      "depends_on": [
        "M23-WAVE-4"
      ]
    },
    {
      "id": "M23-WAVE-6",
      "name": "Continuous improvement",
      "depends_on": [
        "M23-WAVE-5"
      ]
    }
  ],
  "dependency_order": [
    "M23-WAVE-0",
    "M23-WAVE-1",
    "M23-WAVE-2",
    "M23-WAVE-3",
    "M23-WAVE-4",
    "M23-WAVE-5",
    "M23-WAVE-6"
  ],
  "circular_dependencies": [],
  "missing_prerequisites": [],
  "executable_rollout": true
}
