# QC findings, task 019

## Finding 1 (Prompt Checker, MAJOR ERROR, WORDING_AMBIGUITY): thread-start count unstated

Decision: Disagree. Prompt is not changed.

Paste text:

This is a Multimodal task and number of thread starts is given by the image, not by the text. Prompt gives pitch $3.00 \, \text{mm}$, which by definition is the axial distance between neighbouring crests. Image shows the bare lead screw on both sides of the carriage, with every thread ridge visible. One ridge, followed across the visible face of the screw from upper outline to lower outline, moves along the screw by one crest spacing. Visible face is half a turn, so $\frac{L}{2} = p$ and lead is $L = 2 p = 6.00 \, \text{mm}$. Thread is two-start.

Reading is discrete, so it leaves no room for a second answer. Shift across the visible face would be $0.5$ crest spacings for one start, $1$ for two, $1.5$ for three and $2$ for four. These cases are far apart in the image, and they give flow rates of $2337.36$, $1912.25$, $1528.22$ and $1253.92 \, \text{mm}^3 \, \text{s}^{-1}$, all more than $2 \, \%$ from each other. Only one of them agrees with the image.

With lead fixed by the image, helix angle follows from $\tan\lambda = \frac{L}{\pi d_2}$ and pitch diameter $10.5 \, \text{mm}$, and every other quantity is stated in the prompt. Answer is unique. Golden Solution Steps 2 and 3 show this reading, and Image Description records the same observation.

Stating number of starts or lead in the text would make the image unnecessary, which the project rules for Multimodal tasks do not allow: required information should sit in the image where possible, and the image must be indispensable.
