"""Comprehensive tests for location_extractor module."""

import unittest
import sys
import os

# Ensure the package root is on the path.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from location_extractor import (
    extract_location_from_description,
    location_is_missing,
    _clean_candidate,
)


class TestLocationIsMissing(unittest.TestCase):
    """Tests for the location_is_missing helper."""

    def test_none_is_missing(self):
        self.assertTrue(location_is_missing(None))

    def test_empty_string_is_missing(self):
        self.assertTrue(location_is_missing(""))

    def test_whitespace_only_is_missing(self):
        self.assertTrue(location_is_missing("   "))

    def test_not_specified_is_missing(self):
        self.assertTrue(location_is_missing("not specified"))

    def test_not_specified_case_insensitive(self):
        self.assertTrue(location_is_missing("Not Specified"))
        self.assertTrue(location_is_missing("NOT SPECIFIED"))

    def test_unknown_is_missing(self):
        self.assertTrue(location_is_missing("unknown"))

    def test_no_location_is_missing(self):
        self.assertTrue(location_is_missing("no location"))

    def test_location_unknown_is_missing(self):
        self.assertTrue(location_is_missing("location unknown"))

    def test_multiple_locations_is_missing(self):
        self.assertTrue(location_is_missing("multiple locations"))
        self.assertTrue(location_is_missing("multiple location"))
        self.assertTrue(location_is_missing("2 locations"))
        self.assertTrue(location_is_missing("3 locations"))

    def test_real_city_not_missing(self):
        self.assertFalse(location_is_missing("San Diego, CA"))

    def test_remote_not_missing(self):
        self.assertFalse(location_is_missing("Remote"))

    def test_military_base_not_missing(self):
        self.assertFalse(location_is_missing("Fort Meade, MD"))


class TestCleanCandidate(unittest.TestCase):
    """Tests for the _clean_candidate internal helper."""

    def test_none_returns_none(self):
        self.assertIsNone(_clean_candidate(None))

    def test_empty_string_returns_none(self):
        self.assertIsNone(_clean_candidate(""))

    def test_whitespace_only_returns_none(self):
        self.assertIsNone(_clean_candidate("   "))

    def test_strips_leading_trailing_punctuation(self):
        result = _clean_candidate(",  Austin, TX  .")
        self.assertEqual(result, "Austin, TX")

    def test_normalizes_whitespace(self):
        result = _clean_candidate("San   Diego,  CA")
        self.assertEqual(result, "San Diego, CA")

    def test_strips_trailing_metadata(self):
        result = _clean_candidate("Austin, TX Travel: 25%")
        self.assertEqual(result, "Austin, TX")

    def test_strips_salary_metadata(self):
        result = _clean_candidate("Denver, CO Salary: $100K-150K")
        self.assertEqual(result, "Denver, CO")

    def test_strips_clearance_metadata(self):
        result = _clean_candidate("Huntsville, AL Clearance: TS/SCI")
        self.assertEqual(result, "Huntsville, AL")

    def test_strips_department_metadata(self):
        result = _clean_candidate("Reston, VA Department: Engineering")
        self.assertEqual(result, "Reston, VA")

    def test_remote_text_returns_remote(self):
        self.assertEqual(_clean_candidate("Remote - US"), "Remote")

    def test_work_from_home_returns_remote(self):
        self.assertEqual(_clean_candidate("Work from home"), "Remote")

    def test_very_long_text_returns_none(self):
        long_text = "A" * 150
        self.assertIsNone(_clean_candidate(long_text))

    def test_afb_suffix_normalization(self):
        result = _clean_candidate("Hanscom, AFB")
        self.assertEqual(result, "Hanscom AFB")

    def test_city_state_extraction(self):
        result = _clean_candidate("Our office is in Arlington, VA near the metro")
        self.assertEqual(result, "Arlington, VA")


class TestExtractLocationFromDescription(unittest.TestCase):
    """Tests for extract_location_from_description main function."""

    # --- None / empty / short inputs ---

    def test_none_returns_none(self):
        self.assertIsNone(extract_location_from_description(None))

    def test_empty_returns_none(self):
        self.assertIsNone(extract_location_from_description(""))

    def test_short_text_returns_none(self):
        self.assertIsNone(extract_location_from_description("Short."))

    def test_no_location_info_returns_none(self):
        desc = (
            "We are looking for a talented software engineer to join our team. "
            "You will build scalable systems and collaborate with cross-functional teams."
        )
        self.assertIsNone(extract_location_from_description(desc))

    # --- Priority A: explicit labels ---

    def test_work_location_label(self):
        desc = (
            "Senior Software Engineer role with competitive pay. "
            "Work Location: San Francisco, CA. "
            "Must have 5+ years experience in Python."
        )
        self.assertEqual(
            extract_location_from_description(desc), "San Francisco, CA"
        )

    def test_location_label_colon(self):
        desc = (
            "Program Manager position available immediately. "
            "Location: Huntsville, AL. "
            "Active Secret clearance required for this role."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Huntsville, AL"
        )

    def test_based_in_label(self):
        desc = (
            "Join our defense analytics team based in Arlington, VA. "
            "We offer great benefits and a collaborative environment."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Arlington, VA"
        )

    def test_position_located_at_label(self):
        desc = (
            "This exciting role is for a data scientist. "
            "Position located at Fort Belvoir, VA. "
            "TS/SCI clearance required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Fort Belvoir, VA"
        )

    def test_located_in_label(self):
        desc = (
            "Our engineering center is located in Colorado Springs, CO. "
            "We are hiring for multiple roles across the department."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Colorado Springs, CO"
        )

    def test_label_with_remote_value(self):
        desc = (
            "Full stack developer needed for our platform team. "
            "Work Location: Remote. "
            "Experience with React and Python required."
        )
        self.assertEqual(extract_location_from_description(desc), "Remote")

    def test_label_strips_trailing_metadata(self):
        desc = (
            "Cyber security analyst position is now open. "
            "Location: Reston, VA Travel: 10% of the time. "
            "CISSP certification preferred."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Reston, VA"
        )

    # --- Priority B: City, State pattern in first 500 chars ---

    def test_city_state_in_head(self):
        desc = (
            "Program Analyst - Austin, TX. "
            "We are looking for a program analyst to support our DoD client. "
            "The ideal candidate has 3-5 years of experience."
        )
        self.assertEqual(extract_location_from_description(desc), "Austin, TX")

    def test_city_state_multi_word_city(self):
        desc = (
            "Deployment Operations Manager - Costa Mesa, CA. "
            "Anduril Industries is a defense technology company building next-gen systems."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Costa Mesa, CA"
        )

    def test_city_state_hyphenated_city(self):
        desc = (
            "Technical Lead position at Wright-Patterson, OH air base complex. "
            "Must be comfortable working in a classified environment."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Wright-Patterson, OH"
        )

    def test_city_state_not_in_head_uses_later_priority(self):
        # City/State appears after 500 chars; should fall through to other priorities
        padding = "x " * 300  # 600 chars
        desc = (
            f"Some generic opening paragraph about our company. {padding}"
            "Our office is in Portland, OR and we love it here."
        )
        # No label, no city/state in head, no military, no remote => None
        self.assertIsNone(extract_location_from_description(desc))

    # --- Priority C: Military / DoD installations ---

    def test_fort_meade(self):
        desc = (
            "Cybersecurity analyst supporting NSA operations. "
            "This position is at the Fort Meade complex. "
            "TS/SCI with polygraph required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Fort Meade, MD"
        )

    def test_camp_pendleton(self):
        desc = (
            "Logistics coordinator supporting Marine Corps operations. "
            "Day-to-day work takes place at Camp Pendleton. "
            "Secret clearance required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Camp Pendleton, CA"
        )

    def test_navwar(self):
        desc = (
            "Systems engineer for C4ISR programs. "
            "Supporting NAVWAR acquisition programs. "
            "Experience with Navy shipboard systems preferred."
        )
        self.assertEqual(
            extract_location_from_description(desc), "San Diego, CA"
        )

    def test_pentagon_via_label(self):
        # "located at the Pentagon" matches the label pattern first (Priority A),
        # returning "the Pentagon" as-is since _clean_candidate keeps short text.
        desc = (
            "Policy analyst supporting senior leadership. "
            "This position is located at the Pentagon. "
            "Active TS clearance required for daily access."
        )
        self.assertEqual(
            extract_location_from_description(desc), "the Pentagon"
        )

    def test_pentagon_via_dod_lookup(self):
        # Without a label trigger, "pentagon" falls through to Priority C (DoD map).
        desc = (
            "Policy analyst supporting senior leadership at the Pentagon "
            "working on national security policy and strategy documents. "
            "Active TS clearance required for daily access."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Arlington, VA"
        )

    def test_redstone_arsenal(self):
        desc = (
            "Missile defense program analyst needed. "
            "Work will be performed at Redstone Arsenal. "
            "PMP certification strongly preferred."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Huntsville, AL"
        )

    def test_joint_base_lewis_mcchord(self):
        desc = (
            "Training specialist for Army readiness programs. "
            "Assignment at Joint Base Lewis-McChord. "
            "Prior military experience preferred but not required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Tacoma, WA"
        )

    def test_niwc_pacific(self):
        desc = (
            "Software developer for Navy C2 systems. "
            "Supporting NIWC Pacific projects in the cyber domain. "
            "Agile/DevSecOps experience required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "San Diego, CA"
        )

    def test_patuxent_river(self):
        desc = (
            "Flight test engineer for rotary wing programs. "
            "On-site at Patuxent River test facility. "
            "Aerospace engineering degree required."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Patuxent River, MD"
        )

    # --- Priority D: Remote indicators ---

    def test_remote_keyword(self):
        desc = (
            "Data engineer for our cloud infrastructure team. "
            "This is a fully remote position open to US-based candidates. "
            "AWS and Terraform experience required."
        )
        self.assertEqual(extract_location_from_description(desc), "Remote")

    def test_work_from_home(self):
        desc = (
            "Customer success manager for enterprise accounts. "
            "You will work from home with occasional travel to client sites. "
            "SaaS experience preferred."
        )
        self.assertEqual(extract_location_from_description(desc), "Remote")

    def test_distributed_keyword(self):
        desc = (
            "Staff engineer for our platform team. "
            "We are a distributed team across multiple time zones. "
            "Strong async communication skills needed."
        )
        self.assertEqual(extract_location_from_description(desc), "Remote")

    def test_us_remote_keyword(self):
        desc = (
            "Product manager for defense analytics platform. "
            "This role is US-Remote with quarterly on-sites. "
            "Clearance required within 6 months of start."
        )
        self.assertEqual(extract_location_from_description(desc), "Remote")

    # --- Priority ordering: label beats city/state beats military beats remote ---

    def test_label_beats_city_state(self):
        desc = (
            "Software engineer at our Denver, CO campus. "
            "Work Location: Reston, VA. "
            "Relocation assistance available."
        )
        # Label (Reston, VA) should win over city/state in head (Denver, CO)
        self.assertEqual(
            extract_location_from_description(desc), "Reston, VA"
        )

    def test_city_state_beats_military(self):
        desc = (
            "Analyst in Tampa, FL supporting CENTCOM operations. "
            "Occasional travel to Redstone Arsenal for program reviews. "
            "Active TS/SCI required."
        )
        # City/State in head (Tampa, FL) should win over military (Redstone Arsenal)
        self.assertEqual(
            extract_location_from_description(desc), "Tampa, FL"
        )

    def test_military_beats_remote(self):
        desc = (
            "This position offers some remote flexibility. " * 3
            + "Primary duty station is Fort Belvoir. "
            + "Must be on-site 3 days per week minimum."
        )
        # Fort Belvoir should win over "remote" keyword
        self.assertEqual(
            extract_location_from_description(desc), "Fort Belvoir, VA"
        )

    # --- Edge cases ---

    def test_multiline_description(self):
        desc = (
            "Title: Systems Engineer\n"
            "Location: Colorado Springs, CO\n"
            "Department: Space Systems\n"
            "We need a systems engineer for satellite ground systems."
        )
        self.assertEqual(
            extract_location_from_description(desc), "Colorado Springs, CO"
        )

    def test_extra_whitespace_normalized(self):
        desc = (
            "Program   Analyst\n\n\n"
            "  Work   Location:    San   Diego,   CA  \n\n"
            "Must have 5 years experience in defense acquisition."
        )
        self.assertEqual(
            extract_location_from_description(desc), "San Diego, CA"
        )


if __name__ == "__main__":
    unittest.main()
