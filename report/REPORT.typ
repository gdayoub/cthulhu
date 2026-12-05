#let team-lead = "George Dayoub"
#let team-member = "Atharv Madne"

#set document(title: "CTHULHU", author: (team-lead, team-member))
#set page(paper: "us-letter", margin: 0.75in, numbering: "1", number-align: center)
#set text(font: "Times New Roman", size: 11pt, weight: "regular", fill: black)
#set par(justify: true, leading: 0.65em)
#set heading(numbering: "1.1")
#set table(inset: 5pt, stroke: 0.5pt + rgb("dddddd"), fill: none)
#show heading: set text(size: 12pt, weight: "bold", fill: black)
#show heading.where(level: 2): set text(size: 11pt, weight: "bold")
#show heading.where(level: 1): section => block(
  width: 100%, breakable: false, sticky: true,
  inset: (bottom: 4pt), stroke: (bottom: 0.6pt + black),
)[#align(center)[#section]]
#show figure.caption: set text(size: 10pt)
#show raw: set text(font: "Times New Roman")
#show strong: text => text.body


#align(center)[
  #text(size: 16pt)[CTHULHU]
  #v(0.25em)
  Can a Staff Message Change a Whole Stadium’s Exit Plan?
  #v(0.6em)
  Team leader #team-lead \
  Team member #team-member \
  Penn State, CMPSC 448
]

= Introduction

I wanted to know what happens to the rest of a plan when one piece of it stops working. In my example I’m following the yellow group in Section WB at Beaver Stadium. Its first route goes through Gate B to the Bryce Jordan Center. A supervisor reports that Gate B closed. I need to know which other gate can take the group and whether there’s room at the building after it. Giving everyone the same backup gate could use the last space twice.

I built a classroom exercise on the football map. It starts with all six gates open and one group in each of the 103 mapped areas. A user can send a staff message, type their own message or follow any other section. The app shows the new route on two maps and keeps the old route as a dashed line. Clicking the report shows the exact words behind the change.

I tested two questions.

- RQ1. Can the system turn a short staff report into a complete assignment without overbooking a gate or its receiving site?
- RQ2. Does asking a second language model role to check the first one help enough to justify the extra call?

#figure(image("football-maps-1.png",width:100%),caption:[Section WB after the first message. The dashed line shows the old route through B. The solid line goes through E and continues to Ag Arena on the campus map.])

The section names and colors come from the #link("https://gopsusports.com/beaver-stadium-a-z-guide")[Penn State Athletics stadium guide]. The campus drawing uses local #link("https://www.openstreetmap.org/copyright")[OpenStreetMap] data. I made up the messages, group slots and alternate assignments. The indoor lines connect labels on a diagram. The gray and pink areas get outside routes only in this exercise. For an actual incident, students should follow stadium staff, signs and PA instructions.

#pagebreak()
= How I made it

== Two agents read the same evidence

I ran Qwen3.8-27B locally with llama.cpp at temperature zero. RAVEN’s job is to extract the location, its status and any numerical group limit from a message. It also has to copy an exact quote. The code checks that every named location is in the exercise and that the quote appears in the supplied text. OMEN receives the original message and RAVEN’s actual proposal. It can revise the status, remove an unsupported claim or keep the proposal. Its output goes through the same validation. The model never receives the answer key.

The two roles solve different parts of the reading problem. A gate can be open with room for just two groups. A message can say a receiving site is full without saying anything about its gate. An exact quote proves that some words appear in the text. It does not prove the model interpreted them correctly. That is the reason I tried a second reader. The app saves the actual prompts, responses and timing and shows each call as it runs. A failed request leaves the last completed assignment in place.

== How the system decides who moves

The application supplies the source name, source type and the time the author wrote the message. Python keeps spectator reports in the log. A staff report can update a location. An older report cannot undo a newer one, and conflicting staff reports with the same time leave that location unconfirmed. Each affected group then tries another gate and receiving site from the exercise’s fixed list. The model reads the message. Python does the arithmetic.

I first give groups their preferred pairs where both ends have a slot. Then I place displaced groups in section-label order. A successful assignment uses one slot at the gate and one at the site. Gates D and E both draw from the same Ag Arena total. A group with no usable pair stays unassigned. Every update replans the same round. I do not assume that a displayed route means a group has already walked it.

== The four messages I ran

#table(columns:(1.5fr,1fr,1.65fr,0.8fr),
[New information],[WB uses],[After exiting],[Groups moved],
[Opening roster],[Gate B],[Bryce Jordan Center],[0],
[Gate B closed],[Gate E],[Ag Arena],[28],
[Gate E full],[Gate C],[IM Building],[35],
[IM Building full],[Gate F],[Multi-Sport],[51],
[Gate B open again],[Gate B],[Bryce Jordan Center],[28])

The four stages above come from saved model runs. After the first message, E had 35 of its 37 slots assigned and Ag Arena had 47 of 49 assigned. When the IM Building filled up, C was still open. The receiving site was enough to rule out that pair. A user can click *Why this route?* to see that check on their own section.

#pagebreak()
= How I tested it

I wrote seven messages and a separate expected outcome for each. Four cover the walkthrough. The other three set a two-group limit, make a spectator claim and deliver an older staff report. For each scored message I gave all three methods the same preceding board. That keeps a mistake on one trial from changing a later method comparison. I also recorded the four-step demo continuously so that one live answer really does become the next step’s starting point.

The counting baseline uses the existing keyword votes. It can recognize words such as “closed” and “full” but combines both as closed and has no numerical limit field. The single-model baseline reads the message once. The team uses both roles. All three use the same source checks and allocator. An exact board has to match every status and numerical limit across all 11 locations. A correct plan has to match the gate and destination for all 103 areas. I counted actual requests and elapsed time, including validation, with the model already loaded.

#table(columns:(1.6fr,1.2fr,1.3fr,.75fr,1fr),
[Method],[Exact boards],[Correct plans],[Calls],[Total time],
[Counting rules],[4/7],[5/7],[0],[0.035 s],
[Single Qwen],[7/7],[7/7],[7],[45.0 s],
[Two agents],[7/7],[7/7],[14],[89.0 s])

The route score by itself hid an error. On the Gate E message, counting marked E closed instead of full. Either status blocked the route, so the assignments still matched. It also missed the message that left B open with a total of two group slots. In all seven trials each method found space for all groups and left zero locations unconfirmed. I tested the missing-space case separately in code. With every reception site full, all 103 groups stayed unassigned. With only two shared slots at Ag Arena, D and E assigned two groups there in total.

= What I learned

Both Qwen methods got every football case right. I compared RAVEN and OMEN’s saved answers by location, status and numerical limit. OMEN changed none of those fields on the seven messages. It used about 44.7 seconds of model time. The second view lets me inspect an answer but these results do not show it improved accuracy. I would test running it only on messages with uncertain wording or conflicting claims, and compare that policy on new examples.

I kept a separate earlier experiment with copied and delayed bulletins. On its eight independent cases the counting rules matched three plans, Qwen alone matched seven and the earlier team matched eight. That team also got explicit source and time checks. Its final review changed none of those eight plans, so I cannot give the extra model call all the credit. I kept those scores separate because the earlier task only filtered published options.

One browser test caught a different kind of mistake. Both agents read the two-group limit correctly, but refreshing the page could leave WB on its old route. The model log alone looked right. I save the complete assignment before redrawing the map and test that order. Windows also refused to replace a journal in the OneDrive Desktop folder during a live run. I moved the working journals to local app data and kept the recorded examples with the code.

The main limitation is that I wrote the messages and chose the alternate pairs. Seven related reports on one venue cannot establish how the system would handle real radio traffic or a packed stadium. The strongest result I can demonstrate is smaller. A new sentence can change a location’s status or capacity, and I can trace exactly how that changes one group’s complete route.
