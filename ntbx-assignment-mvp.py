#!/usr/bin/env python3
import json
import os
import sys
import requests
"""
Name: ntbx-assignment-mvp.py
Author: Justin W. Brassell
Scope: Write a python script that interacts with the API to:
    a. List all sites
    b. Create a new site called “demo-site-1” with status set to “Planned”
    , and a tag of “new dc buildout”
    c. Handle error checking in case the site already exists
"""

NETBOX_URL = os.getenv("NETBOX_HOST", "http://localhost:8000")
NETBOX_TOKEN = os.getenv("NETBOX_TOKEN", "your_token_goes_here")

# Challenge Constants
SITE_NAME = "demo-site-1"
SITE_SLUG = "demo-site-1"
SITE_STATUS = "planned"
TAG_NAME = "new_dc_buildout"


def get_headers():
    """
    Returns the HTTP headers required for NetBox authentication.
    We need the Token and we need to tell the server we want JSON.
    """
    return {
        "Authorization": "Token " + NETBOX_TOKEN,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def get_all_sites():
    """
    Connects to NetBox and pulls a list of all sites.
    It handles pagination (if there are more than 50 or 100 sites).
    Returns a list of site dictionaries.
    """
    headers = get_headers()
    # Start at the API endpoint for sites
    url = "{}/api/dcim/sites/".format(NETBOX_URL)
    all_sites = []

    print("Retrieving site list...")

    while url:
        # Make the request
        response = requests.get(url, headers=headers)

        # specific error check
        if response.status_code != 200:
            print("Error fetching sites: " + response.text)
            sys.exit(1)

        data = response.json()

        # Add the results from this page to our big list
        if "results" in data:
            all_sites.extend(data["results"])

        # NetBox gives us a 'next' URL if there are more pages.
        # If it's null, that's it.
        url = data.get("next")

    return all_sites


def create_tag_if_missing(tag_label):
    """
    Checks if a tag exists. If it doesn't, it creates it.
    Returns the ID of the tag so we can use it on the site.
    """
    headers = get_headers()

    # Check if tag exists first
    check_url = "{}/api/extras/tags/?name={}".format(NETBOX_URL, tag_label)
    response = requests.get(check_url, headers=headers)

    if response.status_code == 200:
        results = response.json().get("results")
        if len(results) > 0:
            # Tag exists, return its ID
            print("Tag '{}' found.".format(tag_label))
            return results[0]["id"]

    # If we are here, we need to create it
    print("Tag '{}' missing. Creating it...".format(tag_label))
    payload = {
        "name": tag_label,
        "slug": tag_label.lower().replace("_", "-"),  # simple slugify
        "color": "c0c0c0"  # grey
    }

    post_url = "{}/api/extras/tags/".format(NETBOX_URL)
    post_resp = requests.post(post_url, headers=headers, json=payload)

    if post_resp.status_code == 201:
        return post_resp.json()["id"]
    else:
        print("Failed to create tag: " + post_resp.text)
        sys.exit(1)


def main():
    """
    Main logic for the TechOps challenge.
    1. List sites
    2. Check for demo-site-1
    3. Create it if missing
    """

    # Double check we have a token before starting
    if NETBOX_TOKEN == "your_token_goes_here":
        print("Please set your NETBOX_TOKEN at the top of the script or in env vars.")
        sys.exit(1)

    # [cite_start]1. List all sites [cite: 8]
    current_sites = get_all_sites()
    print("--- Current Sites ---")
    for site in current_sites:
        print("Name: " + site["name"])
    print("---------------------")

    # We loop through the list we just got rather than making a new API call
    site_exists = False
    for site in current_sites:
        if site["name"] == SITE_NAME:
            site_exists = True
            break

    if site_exists:
        print("Site '{}' already exists. Nothing to do.".format(SITE_NAME))
    else:
        #  Create the new site
        print("Site '{}' does not exist. Preparing to create...".format(SITE_NAME))

        # We need the tag ID first
        tag_id = create_tag_if_missing(TAG_NAME)

        payload = {
            "name": SITE_NAME,
            "slug": SITE_SLUG,
            "status": SITE_STATUS,
            # NetBox API expects a list of IDs for tags. Note that if we expected to use this long term, it would be good to iterate through the tags and dynamically build the list.
            "tags": [tag_id]
        }

        url = "{}/api/dcim/sites/".format(NETBOX_URL)
        headers = get_headers()

        response = requests.post(url, headers=headers, json=payload)

        if response.status_code == 201:
            print("Success! Created site '{}' with status '{}' and tag '{}'.".format(
                SITE_NAME, SITE_STATUS, TAG_NAME
            ))
        else:
            print("Failed to create site. API Error:")
            print(response.text)


if __name__ == "__main__":
    main()
