# Final demo checklist

Script and exact words: [demo guide](../docs/FINAL_DEMO_GUIDE.md).

## Before the event
- [ ] Send the [questions about the BLIND sites](ORGANISER_CLARIFICATION_REQUIRED.md) to the organisers. **The most urgent item**
- [ ] Create the demo case once (steps in the guide)
- [ ] Rehearse aloud with a timer, on the demo computer
- [ ] Try the app once with the Wi-Fi switched off
- [ ] Copy the screenshots in `docs/screenshots/warm` to a USB stick
- [ ] Decide whether to commit the local changes. Nothing has been committed

## One hour before
- [ ] Plug in the charger. Turn off sleep, updates and notifications
- [ ] Close other large programs: aim for 3 GB of free memory
- [ ] Set the browser zoom to 100% and check the projector

## 15 minutes before
- [ ] Start: `cd D:\Projects\ooty`, then `.\run_dashboard.ps1`
- [ ] Open the eight tabs in the order given in the guide
- [ ] Koala says *potentially unfamiliar*; squirrel says *potentially unfamiliar*; toucan says *Gracula indica*
- [ ] Ghost Population shows the provisional notice
- [ ] Do not reload the tabs

## Say
- [ ] "Potentially unfamiliar", never "new species"
- [ ] "Experimental" for the sound models
- [ ] "Provisional" for the BLIND results, and "synthetic" for their data
- [ ] "Demo records", not "live cameras"

## Do not say
- That photo and sound together are more accurate. This is not measured.
- That ecology improves the models. It is context.
- That nearby records prove an animal was there, or that no records prove it is absent.
- That confidence is the chance of being right.

## If something breaks
| Problem | Do this |
|---|---|
| A page fails | Go to the next tab |
| The app stops | Run `.\run_dashboard.ps1` again. It was ready in 14 seconds in our test. Saved cases remain, but prepared results must be loaded again |
| Port in use | `.\run_dashboard.ps1 -Port 8502` |
| Nothing works | Show the screenshots |
