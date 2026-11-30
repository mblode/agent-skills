# Website and product UI: let the user keep the booking

Our adaptation, with an invented appointment site. A visitor with a Tuesday repair slot wants Thursday instead. The shop is busy. If Thursday goes to someone else during the change, the visitor would rather keep Tuesday than join the queue again. The most important line in this flow is the one that tells the visitor what they still have.

A website visitor can land on the middle of a story, reload it, or walk away. Put the existing appointment on every screen where its fate is in doubt. The goal is an informed choice, including the choice to do nothing. Do not make uncertainty about losing Tuesday the price of seeing the Thursday options.

## A paper prototype with a losing branch

Version one has three cards: **Your booking** with a *Change* button; **Pick a time** with Thursday highlighted; and **Thanks!** The designer knows the highlight means a tentative selection. Someone reaching for a phone to update their calendar has no reason to know that. And if the next card says “Time unavailable,” the person still cannot tell whether they have a repair appointment.

For the recut, write these cards and hand them over only in response to what the tester does:

| State | Visible words and available choice |
| --- | --- |
| A. Booking | “Booked: Tuesday 10:00. Wheel repair.” Button: **Look for another time**. |
| B. Browsing | “You still have Tuesday 10:00.” Option: **Thursday 14:00**. Link: **Keep Tuesday and leave**. |
| C. Review | “Change Tuesday 10:00 to Thursday 14:00? Tuesday stays yours unless the change succeeds.” Buttons: **Confirm change** and **Keep Tuesday**. |
| D. Success | “Booked: Thursday 14:00. Tuesday 10:00 has been released.” Link: **View appointment**. |
| E. Slot taken | “Thursday 14:00 was just booked. You still have Tuesday 10:00.” Buttons: **See other times** and **Keep Tuesday and leave**. |

At review, a visitor may expect they have already moved because their selected time is on screen. The question and the two labelled outcomes are evidence that they have not. After confirmation, show D only when the booking service acknowledges the change. This copy commits the service to a real guarantee: it must secure the new slot and release the old as one change. If it actually cancels first, rewrite the service or state the risk before the visitor proceeds.

A lost response is different from a lost slot. If confirmation times out, neither D nor E is justified. Show “Checking which appointment is booked” and a route to check the current booking. Do not invite another confirmation while the first change might have succeeded. On reload, look up the booking, rather than replaying the last card from browser history.

## A blind task with no preferred ending

Give a fresh participant only this prompt: “You're booked Tuesday. Find out whether Thursday works. Stop wherever you'd feel comfortable leaving the site.” Don't ask them to confirm. At the stopping point ask what the shop expects them to do and which words support that belief. Use a separate run where the tester does confirm and hand over the slot-taken card. If either tester puts Thursday in their calendar without evidence of success, revise that state rather than decorating the success screen.

Paper cannot test focus order, a status announcement or concurrent bookings. Check those in a working build, with keyboard and screen reader, and with two sessions attempting the last slot. [W3C's explanation of status messages](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html) is relevant when an outcome appears without moving focus. A clear card is a promise to implement and verify, not proof that the system keeps it.
