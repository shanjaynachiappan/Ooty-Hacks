# Questions for the organisers

23 December 2026. **The BLIND run is stopped until questions 1 and 2 are answered.**

## Message to send
> Hello, we are working on Mission 02, The Ghost Population. The brief says to use CAL sites for development and to analyse BLIND sites independently, but we could not find a list of either. Please can you help with these points?
>
> 1. **Which sites are CAL and which are BLIND?** A list of all 120 site IDs would be ideal.
> 2. If there is no list: `reference_occupancy.csv` has labels for 60 of the 120 sites, 20 in each region. Are those exactly the CAL sites, and are the other 60 exactly the BLIND sites?
> 3. **Do you want a predictions file for the BLIND sites?** If so, which file type, columns, and rows? For example: one row per site, species and wave, with a probability from 0 to 1.
> 4. Do you also want losses (W0 to W3), uncertainty intervals or region trends in a file? Is there a required threshold or label?
> 5. Do you want the field plan as a file? Must its sites be BLIND sites only, or may CAL sites be chosen?
> 6. How will this mission be scored, what is the deadline, and where do we submit?
>
> Please do not send us the true presence values for BLIND sites. Thank you.

## Where we looked
| Source | Found |
|---|---|
| `PS2_THE_GHOST_POPULATION_Participant_Mission.pdf` | The terms CAL and BLIND, the 30-unit budget and two sites per region. No site list, no file format |
| `PS2_1.pdf` | General requirements for the platform. Nothing on CAL, BLIND or file format |
| File embedded in each PDF | A Content Credentials signature, not data |
| The dataset ZIP | Six tables. No column, comment or file names the groups |
| Project folders, Downloads, Documents, Desktop | No other organiser file |

Emails, chats and the event website were not searched.

## When the answer arrives
Save the list as `Input_Datasets/Ghost_Population/Split/official_sites.csv`:
```
site_id,set
SITE-001,CAL
```
Use the organisers' values, not ours. If they only confirm question 2 in writing, the list can be made from that, and their message should be kept.

`predict.py` then checks all 120 IDs and stops if any is missing, repeated or different from the locked split. **If the list differs, the model must not be used on BLIND as it is,** because it may have been trained on a BLIND site.
