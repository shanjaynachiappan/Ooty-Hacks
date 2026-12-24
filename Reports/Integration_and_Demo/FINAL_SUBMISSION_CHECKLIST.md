# Final submission checklist

State on 23 December 2026. A tick means it was done and checked. "Owner" is the image track lead.

## Ready
- [x] Two photo models, frozen, with checksums that match
- [x] Dashboard with seven workspaces and investigation cases, tested in Edge on Windows with the real models: [validation](DASHBOARD_VALIDATION_REPORT.md)
- [x] Ghost Population analysis, field plan and dashboard page: [results](../Ghost_Population/GHOST_POPULATION_RESULTS.md)
- [x] Submission text: [SUBMISSION.md](../../docs/SUBMISSION.md)
- [x] Results chart: [image_results.png](../../assets/image_results.png)
- [x] Demo guide with script and expected results: [FINAL_DEMO_GUIDE.md](../../docs/FINAL_DEMO_GUIDE.md)
- [x] Launch notebook: [06_Launch_Dashboard.ipynb](../../Notebooks/06_Launch_Dashboard.ipynb). Its main cells ran on Colab on 23 December; the link was not opened in a normal browser
- [x] Ten demo photos on the owner's computer, with [credits](../../docs/demo_photo_credits.md)
- [x] Public ecological data on two dashboard pages, as context: [validation](../Ecology/STAGE_6_FINAL_VALIDATION.md)
- [x] The whole demo run on Windows with the real models: [status](FINAL_PROJECT_STATUS.md)
- [x] Limits and failures stated: [limitations](../../docs/limitations.md)
- [x] Audit of all input images: [report](../IMAGE_INPUT_DATASET_AUDIT.md)

## Owner must do
- [ ] Approve the commit and push of the changes made on 23 and 24 December
- [ ] Ask the organisers whether the 60 unlabelled sites are the BLIND sites, and what file format they want
- [ ] Try the app once on this computer with the network turned off
- [ ] Run the launch notebook in Colab and **upload a photo through the Colab link**, if you present from Colab
- [ ] Rehearse the five-minute script once, on the computer and network for the event
- [x] Screenshots of the real pages, as a backup: [folder](../../docs/screenshots)
- [ ] Choose a licence for the code, or keep "no licence chosen"
- [ ] Check that the event's form has the right repository link, branch and team names

## Team decisions, not needed for the photo demo
- [ ] Whether photo and sound should also be fused for other animals. Today they are only compared
- [ ] Whether to test unfamiliar birds
- [x] New sound models: delivered, checked and connected ([audit](AUDIO_DELIVERY_AUDIT.md))
- [ ] Whether to run the sealed sound tests. Each can be scored once

## Files
**Submit or show:** the repository branch, `docs/SUBMISSION.md`, `docs/FINAL_DEMO_GUIDE.md`, `README.md`, `Reports/Integration_and_Demo/FINAL_PROJECT_STATUS.md`, `Reports/Ghost_Population/GHOST_POPULATION_RESULTS.md`, `Reports/Ghost_Population/GHOST_POPULATION_VALIDATION_REPORT.md`, `assets/image_results.png`. From the dashboard, if the organisers want files: `provisional_field_plan.csv`, `provisional_blind_cases.csv` and `provisional_blind_presence.csv`.

**Keep private:** `Models/` weights, `Input_Datasets/`, `Observations/`, `src/ecology/species_ecology.json`, all media, ZIP files, per-file lists and predictions. Git ignores them.

## Do not claim
- That public ecological data improved the models
- That the app finds new species
- An accuracy for photo and sound together
- That unfamiliar birds are detected at a measured rate
- That it is better than existing apps
- That BLIND results in Ghost Population have been checked, or that they describe a real forest
- That demo records come from live devices
- That results on the demo photos measure accuracy
