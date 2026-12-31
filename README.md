# Memory-based FFT in radix 2³

**How one 64-point transform becomes a flow graph, a pipeline and a memory-based processor, first in radix 8 and then in radix 2³.**

Abdolvahab Khalili Sadaghiani · [ORCID 0000-0003-4870-2768](https://orcid.org/0000-0003-4870-2768) · [MIT License](LICENSE)

The author's papers on FFT and DCT processors are the [references 12 to 18](#author-papers). The sister page [Memory-based FFT in radix 2⁴](https://github.com/VKHS/Memory-Based-FFT-Radix-2-to-the-Fourth) goes the same way with 256 points and [compares the two](https://github.com/VKHS/Memory-Based-FFT-Radix-2-to-the-Fourth#family).

<a id="film-1"></a>

<img src="figures/film-01-processor-in-3d.svg" width="960" height="700" alt="Film: 64 samples of two tones fall into eight memory banks and stand there as pillars. In every clock eight pillars pass the read rotator, three rows of arches, the twiddle factors and the write rotator and fly back to their places. After sixteen clocks two towers are left, X[11] and X[38].">

**Film 1.** The memory-based radix-2³ processor and the values of a signal. 64 samples of two tones fall into eight memory banks. In every clock eight words leave eight banks, meet in pairs under the arches and fly back to the places they came from. After 16 clocks two towers are left, one for each tone. [Section 4.6](#signal) explains what to look for.

<img src="figures/01-overview.svg" width="960" height="596" alt="Six machines in two rows and three columns. Rows: radix 8 and radix 2 cubed. Columns: flow graph, pipeline, memory-based processor, each with its number of adders, multipliers and clocks for N = 64.">

**Figure 1.** One transform, six machines. Every row starts with the flow graph, where each butterfly is a unit of its own. Folding it once gives the pipeline, with one unit per stage. Folding it again gives the memory-based processor, with one unit for all stages. The second row repeats the three steps after the radix-8 butterfly has been opened into three radix-2 levels.

1. [The FFT in radix 8](#part-1)
2. [From the flow graph to a pipeline](#part-2)
3. [From the pipeline to a memory-based processor](#part-3)
4. [One step further: radix 2³](#part-4)
5. [The differences](#part-5)
6. [The machines in Verilog](#part-6)
7. [Run it yourself](#part-7)

**Fifteen films follow the data clock by clock.** They run by themselves. To stop a film and go through it one clock at a time, download [`clock-by-clock.html`](clock-by-clock.html) and open it in a browser.

| | Films |
|---|---|
| Radix 8 | [2 the FFT itself](#film-2) · [3 R8SDF pipeline](#film-3) · [4 R8MDC pipeline](#film-4) |
| From the pipeline to the memory | [5 belt and shelf](#film-5) · [6 stored and recalled](#film-6) · [7 memory-based processor](#film-7) |
| From radix 8 to radix 2³ | [8 the butterfly opens](#film-8) · [9 R2³SDF pipeline](#film-9) · [10 both on the same clock](#film-10) |
| Radix 2³ in the memory | [11 eight words per clock](#film-11) · [12 one word per clock](#film-12) |
| A signal in radix 2³ | [1 the processor in 3D](#film-1) · [13 four control bits](#film-13) · [14 one clock in slow motion](#film-14) · [15 the pipeline in 3D](#film-15) |

**The interim results have graphics of their own.** [Sections 3.2 to 3.5](#interim) show how they are stored and recalled when the pipeline becomes a memory-based processor. [Film 8](#film-8), [Film 10](#film-10) and [Figure 23](#figure-23) show what happens to them when radix 8 becomes radix 2³.

**The machines are here in Verilog too.** [Section 6](#part-6) puts the crucial lines of the flow graph, the pipeline and the memory-based processor side by side and shows what changes from radix 8 to radix 2³. [Figure 29](#figure-29) follows one word through the waveforms of all three.

**The colours follow one system.**

- Cool colours are data, one colour for each value from 0 to 7. A word has the colour of the butterfly it waits for. Figures 12 and 14 use the same colours for the bank and Figure 13 (a) for the slot.
- Warm colours are rotations. Orange-red is a full complex multiplier. Yellow is the fixed 45° rotation $`W_8`$, which needs only adders and two constants. An empty outline is $`-j`$, which is only a swap and a sign.
- Solid blocks and combs are butterflies, that is, adders and subtractors.
- The films use the same colours in softer tones. In most films word 19 wears a ring, so you can follow one word through all machines.
- In the 3D films a word is a pillar. Its height is the size of the complex number, and the hand on its top is the angle.

All machines are drawn for $`N=64`$, small enough to show every word, every register and every clock. The text gives the rule for any $`N=8^{\nu}`$. The indices, exponents, register contents and clock numbers are read from simulated machines in [`models/`](models), and the tests compare these machines with a reference FFT. The films are drawn from the same data. The models have no extra pipeline registers; in real hardware such registers add a constant latency.

---

<a id="part-1"></a>

## 1. The FFT in radix 8

### 1.1 Two rounds of 8-point transforms

The 64-point DFT is

```math
X[k]=\sum_{n=0}^{63}x[n]\,W_{64}^{\,nk},\qquad W_N=e^{-j2\pi/N}.
```

Computed as written, it takes $`64\times 64=4096`$ complex multiplications. The FFT [1] avoids most of them by writing both indices with two octal digits:

```math
n=8n_1+n_0,\qquad k=k_0+8k_1,\qquad n_1,n_0,k_0,k_1\in\{0,\dots,7\}.
```

The product of the two indices then has four parts:

```math
nk=8\,n_1k_0+64\,n_1k_1+n_0k_0+8\,n_0k_1 .
```

The second part disappears because $`W_{64}^{64}=1`$. The first and the last part belong to 8-point transforms because $`W_{64}^{8}=W_8`$. Only $`n_0k_0`$ remains as a rotation of the 64-point transform:

```math
X[k_0+8k_1]=\underbrace{\sum_{n_0=0}^{7}W_8^{\,n_0k_1}}_{\text{stage 2}}\;\underbrace{W_{64}^{\,n_0k_0}}_{\text{twiddle}}\;\underbrace{\sum_{n_1=0}^{7}x[8n_1+n_0]\,W_8^{\,n_1k_0}}_{\text{stage 1: }A[k_0,n_0]}
```

So the transform has three steps: eight 8-point DFTs, 64 twiddle factors, and eight 8-point DFTs again.

<img src="figures/02-index-map.svg" width="960" height="664" alt="Three 8 by 8 tables: the input indices, the twiddle exponents n0 k0 and the output indices. Below, the magnitudes of a tone at k = 11 after each stage: 64 words of 1, 8 words of 8, one word of 64.">

**Figure 2.** The three tables are the same 64 words of memory at three moments.

- **(a)** The input fills the table row by row. Stage 1 takes one column, the eight samples with the same $`n_0`$, and replaces it by its 8-point DFT. The row number was $`n_1`$; it is now $`k_0`$.
- **(b)** Every word is multiplied by $`W_{64}^{n_0k_0}`$. The first row and the first column have exponent 0. Of the other 49 words, the one with exponent 16 is multiplied by $`-j`$, so 48 true rotations remain.
- **(c)** Stage 2 takes one row, the eight words with the same $`k_0`$, and replaces it by its 8-point DFT. The column number was $`n_0`$; it is now $`k_1`$. The word in row $`k_0`$ and column $`k_1`$ is $`X[k_0+8k_1]`$.
- **(d)** A pure tone at $`k=11`$ shows what the stages do. Stage 1 collects its 64 words in row $`k_0=3`$. Stage 2 collects this row in column $`k_1=1`$. Every stage finds one octal digit of the frequency, the lowest digit first.

<a id="film-2"></a>

<img src="figures/film-02-fft.svg" width="960" height="560" alt="Film: 64 complex numbers as hands of small dials. Butterflies work down the columns, twiddle factors turn the hands, butterflies work along the rows, and two hands are left.">

**Film 2.** The transform with its values, step by step. The input is the sum of two tones, one at $`k=11`$ and a weaker one at $`k=38`$. Each dial is one complex word. Its hand shows the phase, and the size compared with the largest word of the same moment.

- **Stage 1** goes from column to column. The panel on the right shows the eight sums of one butterfly: the eight hands of the column are turned for each $`k_0`$ and put end to end. Six of the eight chains close and give zero. Only $`k_0=3`$ and $`k_0=6`$ get somewhere, because $`11=3+8\cdot 1`$ and $`38=6+8\cdot 4`$.
- **The twiddle factors** turn every hand by $`n_0k_0/64`$ of a circle. No hand changes its length.
- **Stage 2** goes from row to row and adds in the same way. Two words are left: $`X[11]`$ with the size 64 and $`X[38]`$ with the size 38.4.

### 1.2 The radix-8 butterfly

<img src="figures/03-radix-8-butterfly.svg" width="960" height="452" alt="The radix-8 butterfly as a comb with eight dots, its signal flow graph with three radix-2 levels, and the eight powers of W8 on the unit circle.">

**Figure 3.** The 8-point DFT used in both stages is the *radix-8 butterfly* [2].

- **(a)** Its symbol in the following figures is a comb with one dot for every word that it takes and returns.
- **(b)** Inside are three levels of radix-2 butterflies. A radix-2 butterfly is one addition and one subtraction, so there are $`3\times 4\times 2=24`$ complex adders. Between the levels, three words are multiplied by $`-j`$, one by $`W_8`$ and one by $`W_8^3`$.
- **(c)** Even powers of $`W_8`$ are free. $`W_8`$ itself costs two real adders and two real multiplications by the constant $`1/\sqrt2`$, and $`W_8^3=-j\,W_8`$ uses the same hardware. With $`1/\sqrt2\approx 181/256`$ each of these multiplications is only three more real adders ($`5v=v+4v`$, $`165v=5v+32\cdot5v`$, $`181v=165v+16v`$), so no multiplier is needed inside the butterfly.

### 1.3 The flow graph

<img src="figures/04-radix-8-flow-graph.svg" width="960" height="990" alt="The complete 64-point radix-8 flow graph: 64 horizontal lines, eight butterflies with legs eight lines apart, a column with the twiddle exponents, and eight butterflies on neighbouring lines.">

**Figure 4.** The complete radix-8 FFT for $`N=64`$. Three things in this graph decide what the hardware will look like:

- **The computation is in place.** A butterfly returns its results to the lines from which it took its words. 64 words of storage are enough.
- **The leg distance.** The legs of a butterfly are 8 lines apart in stage 1 and 1 line apart in stage 2. These distances become the delays of the pipeline.
- **The output order.** Line $`8a_1+a_0`$ holds $`X[a_1+8a_0]`$: the two octal digits of the line number are exchanged.

For any $`N=8^{\nu}`$ there are $`\nu\,`$ stages with $`N/8`$ butterflies each. In stage $`s`$ the legs are $`N/8^{s}`$ lines apart, and between the stages stand $`\nu-1`$ columns of twiddle factors. For $`N=64`$ this is 384 complex additions, 48 twiddle multiplications, and 32 rotations by $`W_8`$ or $`W_8^3`$ inside the butterflies.

---

<a id="part-2"></a>

## 2. From the flow graph to a pipeline

### 2.1 Fold once: one butterfly per stage

The eight butterflies of a stage do the same work on different words. If the words come one after the other, one butterfly can do the work of all eight, at eight different clocks. This is *folding*.

<img src="figures/05-folding.svg" width="960" height="420" alt="The sixteen butterflies as a table with two rows and eight columns, drawn for four machines. The number in each cell is the clock at which the butterfly runs.">

**Figure 5.** The 16 butterflies as a table, one row per stage. A frame is one piece of hardware, and the number in a cell is the clock at which this butterfly runs.

- **(a)** In the flow graph every butterfly has its own frame.
- **(b), (c)** In a pipeline each row shares one frame. The two pipelines differ in how many words arrive per clock.
- **(d)** In the memory-based processor all butterflies share one frame. That is the second fold, in section 3.

The last line of the figure is the key to all three machines: between two stages a word waits *on a line*, *in a delay*, or *at an address*. Section 3.2 shows the difference.

### 2.2 One word per clock: R8SDF

Let the word of line $`n`$ arrive at clock $`n`$. Lines become clocks, and the legs of a stage-1 butterfly, 8 lines apart, are now 8 clocks apart. The butterfly can start when its last leg arrives; the seven other words wait in seven delays of 8 words. In stage 2 the legs are 1 clock apart, which needs seven delays of 1 word. For any $`N=8^{\nu}`$ the delays of all stages add up to

```math
7\left(\frac N8+\frac N{64}+\dots+1\right)=N-1\ \text{words}.
```

The results go back into the delays from which the words came. This gives the pipeline its name: radix-8 *single-path delay feedback*, R8SDF. The type is described in [3], and [7] is a survey of all pipelined FFTs.

<img src="figures/06-r8sdf-registers.svg" width="960" height="486" alt="All 63 registers of the R8SDF pipeline at clock 59, when the first butterfly computes, and at clock 67, when the registers move their words one place to the right.">

**Figure 6.** The complete R8SDF pipeline for $`N=64`$, drawn register by register. Words move from left to right.

- **(a) Clock 59, stage 1 computes.** Butterfly 3 takes $`x[3],x[11],\dots,x[51]`$ from the right ends of the seven delays and $`x[59]`$ directly from the input. Result $`k_0=0`$ leaves at once. Results $`k_0=1,\dots,7`$ enter the left ends of the delays, where seven places have just become free.
- **(b) Clock 67, stage 1 fills.** The butterfly is idle and the seven delays form one chain of 56 registers. Every word moves one place, one result leaves at the right end, and one sample of the next transform enters at the left end.

Only one word per clock passes from stage 1 to stage 2, so one full multiplier is enough for all twiddle factors.

The clock counter, which counts modulo 64, is the whole control. Written in octal it has two digits: stage 1 computes when the first digit is 7, and stage 2 computes when the second digit is 7. In all other clocks the stage fills.

<a id="film-3"></a>

<img src="figures/film-03-r8sdf.svg" width="960" height="432" alt="Film: words glide through seven arches of eight registers above butterfly 1 and seven single registers above butterfly 2, one register per clock.">

**Film 3.** The R8SDF pipeline in a running stream. The clock counts modulo 64.

- **An arch is one delay.** Its eight registers start and end at a gate of the butterfly. Every word moves one register per clock, in every clock.
- **Clocks 0 to 55.** Stage 1 only fills. The pale words are the new samples. The full ones in front of them are stage-1 results of the transform before.
- **Clocks 56 to 63.** In each clock eight words of one colour stand at the eight gates, and butterfly 1 lights up. The numbers on its bar are the $`k_0`$ of the results. Result 0 leaves at once, the others go into the next arch.
- **Follow the ring.** $`x[19]`$ waits for its seven partners, becomes $`A[2,3]`$, is multiplied by $`W_{64}^{6}`$ and leaves as $`X[26]`$, 63 clocks after it came in.

<img src="figures/07-r8sdf-clocks.svg" width="960" height="560" alt="Clock diagram of the R8SDF pipeline: 128 clocks with input, occupied registers, butterflies, twiddles and output, and the clocks 60 to 77 with every word written out.">

**Figure 7.** The same pipeline over time.

- **(a)** The 56 registers of stage 1 fill with inputs, turn into results within eight clocks, and empty while the next inputs move in. From then on they are always full. Butterfly 1 works in the clocks 56 to 63, and butterfly 2 in one clock of every eight.
- **(b)** Every word between clock 60 and clock 77. $`X[0]`$ leaves at clock $`63=N-1`$. After that one result leaves in every clock, in the order $`X[0],X[8],X[16],\dots`$ of the flow graph.

### 2.3 Eight words per clock: R8MDC

Figure 7 also shows the weakness of R8SDF: each butterfly works in only one clock out of eight. A radix-8 butterfly is busy only if it gets eight new words in every clock. The radix-8 *multi-path delay commutator*, R8MDC, does this. Its lane $`m`$ receives $`x[8m+t]`$ at clock $`t`$.

Now the words need a new order between the stages. Butterfly 1 delivers eight different $`k_0`$ in one clock, but butterfly 2 needs eight words with the same $`k_0`$. The commutator exchanges the two directions: lane $`k_0`$ is delayed by $`k_0`$ clocks, a switch turns by one lane per clock, and lane $`n_0`$ is delayed by $`7-n_0`$ clocks.

<img src="figures/08-r8mdc.svg" width="960" height="574" alt="The R8MDC pipeline with two butterflies, seven multipliers, two triangles of registers and a rotating switch, and four tables that show how the commutator transposes an 8 by 8 block of words.">

**Figure 8.** The R8MDC pipeline and its commutator.

- **(a)** The hardware at clock 11 of a running stream. The two triangles of registers hold 28 words each.
- **(b)** The same 64 words at four places of the commutator. The delays shear the block, the switch turns every column, and the second delays shear it back. Rows have become columns.

Both butterflies now work in every clock and a transform enters every 8 clocks. For any $`N=8^{\nu}`$ the storage is $`N-8`$ words. The price is one full multiplier for every lane with $`k_0\ne 0`$, seven per twiddle column instead of one.

<a id="film-4"></a>

<img src="figures/film-04-r8mdc.svg" width="960" height="560" alt="Film: eight lanes of words pass butterfly 1, wait in a triangle of registers, change lanes in a switch, gather in columns of one colour and pass butterfly 2.">

**Film 4.** The R8MDC pipeline. One transform is coloured. The empty circles belong to the transforms before and after it.

- **In front of the switch** a column holds eight different $`k_0`$, one on each lane. Lane $`k_0`$ waits $`k_0`$ clocks, so the column leaves word by word.
- **The switch** turns by one lane per clock and puts each word on the lane of its $`n_0`$.
- **Behind the switch** a new column gathers. All its words have the same $`k_0`$, so they have the same colour, and they reach butterfly 2 together.
- Both butterflies light up in every clock. The transform is finished 15 clocks after its first samples came in.

The radix-4 member of this family, R4MDC, is the FFT engine of the Bartlett spectral density estimator in [14].

---

<a id="part-3"></a>

## 3. From the pipeline to a memory-based processor

### 3.1 Fold again: one butterfly for all stages

A pipeline has one butterfly per stage, so its hardware grows with $`\log N\,`$. But the stages also do the same work. So fold once more: one butterfly runs all butterflies of stage 1, then all butterflies of stage 2, and so on. Each run through the data is called a *pass*.

The delays cannot follow this fold. A delay makes every word wait for the same number of clocks, 8 in stage 1 and 1 in stage 2, and one delay cannot do both. A memory has no fixed waiting time: a word stays at its address until it is read. So the registers become a RAM of $`N\,`$ words, and the wiring of the delays becomes a sequence of addresses.

| In the pipeline | In the memory-based processor |
|---|---|
| $`\nu\,`$ butterflies, one per stage | 1 butterfly, $`\nu\,`$ passes |
| delays of $`N/8^{s}`$ words | a RAM of $`N\,`$ words, split into 8 banks |
| results feed back into the delays | results return to the addresses they came from |
| commutator with delays and a switch | read rotator and write rotator |
| place of a word in the stream | address of the word |
| octal digits of the clock | counter with the stage and the butterfly number $`b`$ |

The two folds are not limited to the FFT. For the discrete cosine transform there is a pipeline in [15] and a memory-based processor in [16], and [17] computes the rows and then the columns of a two-dimensional DCT on one engine.

<img src="figures/09-memory-radix-8.svg" width="960" height="504" alt="The memory-based radix-8 processor at clock 3: eight banks with their addresses, read rotator, radix-8 butterfly, seven multipliers, write rotator and the write-back path.">

**Figure 9.** The complete processor at clock 3 of stage 1. Every bank delivers one word, the eight framed ones. The read rotator puts them into the order of the slots $`m=0,\dots,7`$, that is, into the order of the butterfly's legs. The results are multiplied by $`W_{64}^{bm}`$, the write rotator turns them back, and they replace the eight words that were read. The colours in the memory show the progress: the words of butterflies 0, 1 and 2 already wait for stage 2.

<a id="interim"></a>

### 3.2 Where the interim results wait

The 64 words $`A[k_0,n_0]`$ are *interim results*: stage 1 has made them and stage 2 has not used them yet. Every machine must keep them for some time and find them again. Here lies the real difference between a pipeline and a memory-based processor. To see it, follow one of them, $`A[2,3]`$, the word 19.

<img src="figures/10-three-ways-to-wait.svg" width="960" height="842" alt="The way of the interim result A[2,3] in three machines. R8SDF: 20 registers in the clocks 60 to 79. R8MDC: 6 registers in the clocks 4 to 9. Memory: one place, address 19, in the clocks 4 to 10. Three tables give the waiting times of all 64 interim results.">

**Figure 10.** One interim result, three ways to wait. In (a) and (b) the number in a circle is the clock at which the word stands there, in (c) it is the address. The orange 6 is the exponent of its twiddle factor $`W_{64}^{6}`$.

- **(a) R8SDF: the word moves.** Butterfly 1 makes $`A[2,3]`$ in clock 59. The word goes through 16 registers of stage 1 and 4 registers of stage 2, one in every clock. Butterfly 2 takes it in clock 79. The machine knows where the word is because it knows how far the word has moved.
- **(b) R8MDC: the word moves less.** It waits 2 clocks on lane 2, changes to lane 3 in the switch and waits 4 clocks more.
- **(c) Memory: the word rests.** It is stored once, at address 19, which is row 2 of bank 5. It is recalled once, 7 clocks later. In between nothing moves. The machine only has to come back to the same address.
- **The tables** give the waiting time of all 64 interim results: $`8k_0+7-n_0`$ clocks in R8SDF, $`7+k_0-n_0`$ in R8MDC and $`8+k_0-n_0`$ in the memory. The wait is long in R8SDF because only one word per clock goes on to stage 2.

A delay does not have to move its words. A shift register works like a conveyor belt. A small memory with a counter as its address works like a shelf, and it does the same job.

<a id="film-5"></a>

<img src="figures/film-05-belt-and-shelf.svg" width="960" height="508" alt="Film: above, eight words move through a shift register, one place per clock. Below, eight words rest in a memory while the address moves from place to place. Both give out the same word in every clock.">

**Film 5.** One delay of eight words, built twice.

- **The belt.** All eight words move on by one place in every clock. That means eight words are written per clock.
- **The shelf.** The address points to one place per clock. The old word leaves, the new word takes its place, and the address goes on to the next place. The seven other words rest. One word is written per clock.
- **The output is the same** in every clock. The belt remembers by moving, the shelf remembers by the address.

<img src="figures/11-seven-delays-one-memory.svg" width="960" height="532" alt="Stage 1 of the pipeline with seven shift registers, with seven small memories under one common address, and as one memory of 64 words. Words written per clock: 56, 7 and 0.">

**Figure 11.** From the seven delays of stage 1 to one memory. The colour is $`k_0`$, the number is $`n_0`$.

- **(a) Seven belts.** These are the 56 registers of Figure 6 (b). All 56 words are written in every clock.
- **(b) Seven shelves.** All seven use the same address. In every clock seven words are taken out, and each is put one shelf further down. A word rests for eight clocks and then moves by one shelf.
- **(c) One memory.** Now the words stop moving. Stage 2 can reach every address, so a result stays where it was stored first. In the picture stage 2 has already used the grey row and takes the next one. The order that was built into the wiring of the delays is now the order of the addresses.

This saves many write operations. The table counts the words written into registers or memory for every input sample:

<!-- writes -->
| | Rule | $`N=64`$ | $`N=512`$ | $`N=4096`$ |
|---|---|---:|---:|---:|
| R8SDF with belts | $`N-1`$ | 63 | 511 | 4095 |
| R8MDC with belts | $`N/8-1`$ | 7 | 63 | 511 |
| R8SDF with shelves | $`7\nu\,`$ | 14 | 21 | 28 |
| memory-based | $`\nu+1`$ | 3 | 4 | 5 |
<!-- end of writes -->

A memory-based processor writes every word once when it is loaded and once in every pass. One access to a RAM needs more energy than one register, so the gain in power is smaller than the gain in this table, but it grows with $`N\,`$.

### 3.3 Eight words from eight banks

The butterfly takes eight words and returns eight words in every clock. A memory with one read port and one write port handles only one of each. Therefore the memory is split into eight banks, and the eight words of every butterfly must lie in eight different banks, in *every* stage.

<img src="figures/12-bank-map.svg" width="960" height="510" alt="Two maps from addresses to banks. With bank = a1 a stage-2 butterfly finds all its words in one bank. With bank = (a1 + a0) mod 8 every row and every column contains all eight banks. The third table shows the addresses inside the eight banks.">

**Figure 12.** Addresses are written as $`a=8a_1+a_0`$. A butterfly of stage 1 is a column of the table, a butterfly of stage 2 is a row.

- **(a)** The simple choice, bank $`=a_1`$, is right for stage 1. In stage 2 all eight words lie in the same bank, and one butterfly would need eight clocks.
- **(b)** The digit sum is right for both stages. The eight addresses of a butterfly differ in exactly one octal digit. This digit runs through 0 to 7, and so does the digit sum modulo 8.
- **(c)** The same map seen from the eight memories: the bank is the digit sum, the row is the address without its lowest digit.

The argument holds for any number of digits, so the rule for $`N=8^{\nu}`$ is

```math
\text{bank}(a)=\Big(\sum_{i=0}^{\nu-1}a_i\Big)\bmod 8,\qquad \text{row}(a)=\lfloor a/8\rfloor .
```

For two banks and radix 2 this is the parity rule of Pease [8], for which Cohen gave a simple control [9]. Johnson solved the problem for any radix [10]. The digit sum also makes the rotators simple. If $`s`$ is the sum of the digits that the butterfly leaves unchanged, slot $`m`$ always lies in bank $`(m+s)\bmod 8`$, so the rotators only have to turn by $`s`$.

### 3.4 The sixteen clocks

First the interim results alone, from the clock in which stage 1 stores them to the clock in which stage 2 recalls them:

<a id="film-6"></a>

<img src="figures/film-06-stored-and-recalled.svg" width="960" height="560" alt="Film: in the clocks 0 to 7 eight results of eight colours are stored per clock in eight different banks. In the clocks 8 to 15 one row of one colour is recalled per clock. A circle around every word grows while it waits.">

**Film 6.** The 64 interim results are stored in one order and recalled in another.

- **Clocks 0 to 7: stage 1 stores.** A butterfly makes eight results with eight different $`k_0`$, so eight colours arrive in every clock. The rotator sends them to eight different banks, and each one goes into the row with the number $`k_0`$.
- **Clocks 8 to 15: stage 2 recalls.** It takes one whole row per clock, eight words of one colour. The second rotator puts them into the order of $`n_0`$.
- **The circle around a word** grows while the word waits. The list on the right shows that the eight words of a row were stored in eight different clocks. They are recalled in the same clock.

The commutator of Figure 8 turns rows into columns with delays and a switch. The memory does it with the order of the addresses.

Now the whole transform:

<a id="film-7"></a>

<img src="figures/film-07-memory-radix-8.svg" width="960" height="560" alt="Film: 64 words rest in eight banks. In every clock eight of them pass the read rotator, the butterfly, the multipliers and the write rotator and return to their addresses.">

**Film 7.** One transform in the memory-based processor.

- **The words rest.** In each clock eight of them leave eight different banks, cross the read rotator, go through the butterfly and the multipliers, cross back and return to the addresses they came from.
- **The dials** show the values of the same 64 words, in the order of Figure 2. The input is that of Film 2. Stage 1 finishes one column per clock, stage 2 one row.
- **Follow the ring.** In the pipelines word 19 travelled through the registers. Here it stays at address 19. It works twice: in clock 3 with the addresses $`3,11,\dots,59`$, and in clock 10 with the addresses 16 to 23.

<img src="figures/13-memory-radix-8-clocks.svg" width="960" height="764" alt="All sixteen clocks of the memory-based radix-8 processor: the address read from each bank, the rotation, the seven twiddle exponents, and five snapshots of the memory.">

**Figure 13.** The whole transform.

- **(a)** One column is one clock. Every bank appears once in every column: no conflict and no idle bank. In stage 1 the addresses run along diagonals of the banks, in stage 2 all banks read the same row.
- **(b)** The multipliers work in stage 1 and pass the words unchanged in stage 2, because the last stage has no twiddle factors.
- **(c)** The memory after every fourth clock. Stage 1 replaces the inputs column by column, stage 2 replaces the results of stage 1 row by row.

### 3.5 More than two stages

For $`N=8^{\nu}`$ the address has $`\nu\,`$ octal digits, and between any two passes all $`N\,`$ words are interim results.

<img src="figures/14-three-passes.svg" width="960" height="640" alt="The memory for N = 512 as a cube of 8 by 8 by 8 words. The word at address 157 meets partners along the first axis in pass 1, along the second in pass 2 and along the third in pass 3. A time line shows how long it rests between the passes.">

**Figure 14.** The memory for $`N=512`$ as a cube of $`8\times 8\times 8`$ words, with one axis for each octal digit of the address. The colour is the bank. The example is the word at address $`157=(235)_8`$.

- **Every pass works along one axis.** The eight partners differ in the highest digit in pass 1, in the middle digit in pass 2 and in the lowest digit in pass 3. In every pass the eight digit sums are different, so the eight words lie in eight different banks.
- **The word keeps its address.** It is recalled, changed and stored again in the clocks 29, 85 and 147. As the first interim result it rests for 56 clocks, as the second for 62. No second memory is needed for interim results.
- **At the end** address 157 holds $`X[346]`$. Here $`346=(532)_8`$ has the same digits in reversed order.

A transform takes $`\nu N/8`$ clocks: 16 for $`N=64`$, 192 for $`N=512`$, 2048 for $`N=4096`$.

**The shortest wait** sets the reserve for the hardware, because an interim result must be back in the memory before it is recalled. The shortest wait is $`N/64`$ clocks, between the first two passes. For $`N=512`$ this is 8 clocks, so up to 7 pipeline registers in the datapath cost no time. For $`N=64`$ it is only one clock: the first butterfly of stage 2 needs a result of every butterfly of stage 1, and with pipeline registers stage 2 has to start a little later.

**Continuous streams.** While one memory is being transformed, the next samples need a place. Two memories of $`N\,`$ words that change their roles after every transform are enough [11]. If one sample arrives per clock, a new transform is due every $`N\,`$ clocks, and the single butterfly needs $`\nu N/8`$ of them. For $`N=4096`$ it is busy half of the time.

Two published estimators are built around such a processor: a 512-point radix-8 FFT with eight banks computes the power spectrum and the bispectrum of biomedical signals in [12], and a radix-2² FFT is the core of the Welch estimator in [13].

---

<a id="part-4"></a>

## 4. One step further: radix 2³

### 4.1 One bit at a time

Radix 8 treats the butterfly as one closed block of 24 adders. Figure 3 showed what is inside: three levels of radix-2 butterflies. **Radix 2³ opens the block and lets every level be a stage of its own.** The additions and rotations stay the same. The unit that can be folded becomes twelve times smaller: 2 adders instead of 24.

<a id="film-8"></a>

<img src="figures/film-08-butterfly-opens.svg" width="960" height="568" alt="Film: eight cards go into a closed radix-8 butterfly and come out as eight results. Then the block opens and the cards pass three levels. The cards contain one, two, four and eight of the inputs.">

**Film 8.** The radix-8 butterfly, first closed and then open. A card is one word. Its eight fields are the eight inputs of the butterfly. A hand in a field means that this input is part of the word, and its angle is the factor of the input.

- **Closed.** Each input word contains one sample, each result contains all eight. What happens in between cannot be seen and cannot be stored.
- **Open.** After level I every word contains two samples, after level II four, after level III all eight. The last cards are the results of the closed block.
- **New interim results.** The words after level I and level II exist in the closed block too, but only inside one clock. In radix 2³ they are words of their own, and words can wait. Everything in this section follows from this.

<img src="figures/15-one-tone.svg" width="960" height="432" alt="A tone at k = 11 in the memory. Radix 8: 64, 8 and 1 words. Radix 2 cubed: 64, 32, 16, 8, 4, 2 and 1 words, one bit of k per level.">

**Figure 15.** The tone of Figure 2 in both algorithms. A radix-8 stage finds three bits of $`k\,`$ at once. A radix-2³ level finds one bit and halves the number of words that the tone occupies. After three levels both have reached the same point, in a different row, because radix 2³ writes the bits of $`k\,`$ in reversed order.

### 4.2 Moving the rotations

The ordinary radix-2 FFT also has radix-2 levels. Its problem is the rotations: general twiddle factors follow every level except the last three. Radix 2³ is radix 2 with its rotations moved to better places. To see how, write the two octal digits of stage 1 with their bits:

```math
n_1=4p_1+2p_2+p_3,\qquad k_0=q_1+2q_2+4q_3 .
```

Level I adds and subtracts the words with $`p_1=0`$ and $`p_1=1`$ and so produces the bit $`q_1`$. Level II turns $`p_2`$ into $`q_2`$, and level III turns $`p_3`$ into $`q_3`$.

<img src="figures/16-moving-rotations.svg" width="960" height="744" alt="The rule for moving a rotation behind a butterfly, the exponents of radix 2 and their new places in radix 2 cubed, and maps of all rotations on the 64 lines for both algorithms.">

**Figure 16.** From radix 2 to radix 2³.

- **(a) The rule.** An angle that is the same on both legs of a butterfly can be applied after the butterfly.
- **(b) The move.** After level I, radix 2 rotates by the exponent $`(16p_2+8p_3+n_0)\,q_1`$. Only $`16p_2q_1`$ depends on $`p_2`$ and has to stay in front of level II. The term $`8p_3q_1`$ may move behind level II, and $`n_0q_1`$ may move behind level II and level III. The same is done with the exponents of level II. What remains after level I is $`1`$ or $`-j`$. What remains after level II is a power of $`W_8`$. All general angles meet after level III, and their sum is $`n_0(q_1+2q_2+4q_3)=n_0k_0`$, exactly the twiddle factor of radix 8.
- **(c) The result.** The number of general rotations falls from 68 to 44. For hardware it matters even more that they now stand in one row of the map instead of three, because in a pipeline every such row is one full multiplier.

Written as formulas, stage 1 has become three short sums and one twiddle factor:

```math
\begin{aligned}
\text{level I} && u&=\sum_{p_1=0}^{1}(-1)^{p_1q_1}\;x[32p_1+16p_2+8p_3+n_0]\\
\text{level II} && v&=\sum_{p_2=0}^{1}(-1)^{p_2q_2}\,(-j)^{p_2q_1}\;u\\
\text{level III} && A[k_0,n_0]&=\sum_{p_3=0}^{1}(-1)^{p_3q_3}\,W_8^{\,p_3(q_1+2q_2)}\;v\\
\text{twiddle} && B[k_0,n_0]&=A[k_0,n_0]\;W_{64}^{\,n_0k_0}
\end{aligned}
```

This is the radix-2³ algorithm of He and Torkelson [5], the next member of the family that started with radix 2² [4].

### 4.3 The flow graph

<img src="figures/17-radix-2-3-flow-graph.svg" width="960" height="1000" alt="The complete 64-point radix-2 cubed flow graph with six levels of radix-2 butterflies, -j after level I, powers of W8 after level II and the full twiddle factors after level III.">

**Figure 17.** The complete radix-2³ FFT on the same 64 lines as Figure 4. Every comb of the radix-8 graph has become twelve small combs of the same colour, four in each level. Compare the two graphs line by line:

- **The leg distances** are 32, 16, 8, 4, 2 and 1.
- **The full twiddle factors** are those of radix 8, but their rows come in the order $`k_0=0,4,2,6,1,5,3,7`$. Reversing the three bits of the row number gives $`k_0`$.
- **The output order** is bit reversal: line $`a`$ holds $`X\,`$ at the index with the six bits of $`a`$ in reversed order.

For any $`N\,`$ the pattern repeats every three levels: $`-j`$, powers of $`W_8`$, full twiddle factors.

### 4.4 The pipeline: R2³SDF

Now fold the graph as in section 2. Every level gets one radix-2 butterfly and one delay as long as its leg distance.

<img src="figures/18-r2-3sdf-registers.svg" width="960" height="494" alt="All 63 registers of the R2 cubed SDF pipeline at the clocks 59 and 35: delays of 32, 16, 8, 4, 2 and 1 words, each with its own radix-2 butterfly.">

**Figure 18.** The R2³SDF pipeline on the same scale as the R8SDF pipeline of Figure 6.

- **The registers are the same.** The first three delays hold $`32+16+8=56`$ words, as many as stage 1 of radix 8. The last three hold $`4+2+1=7`$, as many as stage 2. The total is again $`N-1`$.
- **The full multiplier stands in the same place** between the two groups. Inside a group there is one $`-j`$ and one $`W_8`$ rotator, which is set to $`1,W_8,-j`$ or $`W_8^3`$.
- **The control is the same counter, read in binary.** A level computes when its bit is 1.

At clock $`59=(111\,011)_2`$ the levels I, II and III work at the same time. This is the moment when the radix-8 butterfly works. At clock $`35=(100\,011)_2`$ only level I of the first group works, while the radix-8 butterfly is idle.

<a id="film-9"></a>

<img src="figures/film-09-r2-3sdf.svg" width="960" height="664" alt="Film: words go around loops of 32, 16, 8, 4, 2 and 1 registers and meet their partners at the gates of six small butterflies. Below, the clocks in which each level computes.">

**Film 9.** The R2³SDF pipeline with the same stream as in Film 3.

- **The arches.** Seven delays of 8 have become delays of 32, 16 and 8, and seven delays of 1 have become delays of 4, 2 and 1. There are still 63 registers.
- **At the gates.** A word goes around once and meets the partner that is just coming in. The sum (+) goes on at once, the difference (−) takes the free place in the arch.
- **The bars** show when each level computes. They are the six bits of the clock counter. The large butterfly of Film 3 rests in 56 of 64 clocks; each small one works in half of all clocks.

[Film 15](#film-15) shows the same pipeline in 3D, with the values of a signal.

The two pipelines have the same registers but not the same butterflies. Put them on one clock and follow the eight words of one radix-8 butterfly:

<a id="film-10"></a>

<img src="figures/film-10-same-clock.svg" width="960" height="684" alt="Film: stage 1 of R8SDF above and the first three levels of R2 cubed SDF below, in the same stream. Eight coloured words meet in one clock above and in pairs in twelve small butterflies below. Two counters show the additions, 24 in both.">

**Film 10.** Stage 1 of R8SDF and the first three levels of R2³SDF on the same clock, with 56 registers each. Only the words $`x[3],x[11],\dots,x[59]`$ are coloured.

- **Above, radix 8.** Seven words wait until $`x[59]`$ comes in. In clock 59 the large butterfly makes all 24 additions at once. After that it has nothing to do for these words.
- **Below, radix 2³.** The words meet in pairs. The first pair, $`x[3]`$ and $`x[35]`$, meets in clock 35, the last one in clock 107. No level ever makes more than 2 additions in one clock.
- **The counters** end at the same number, 24.

<img src="figures/19-tower-or-steps.svg" width="960" height="812" alt="The eight words of one butterfly over 120 clocks. In R8SDF they meet at clock 59. In R2 cubed SDF they meet in pairs at the clocks 35, 43, 51, 59, 75, 83, 91 and 107, and the interim results between the levels wait 0 to 48 clocks. Below, the 24 additions as one tower and as steps.">

**Figure 19.** The same eight words over time.

- **(a) One large butterfly.** All eight bars end at clock 59, and eight results begin.
- **(b) Twelve small butterflies.** The bars between them are the new interim results. They wait in the delays for the next level, 0 to 48 clocks after level I and 0 to 24 clocks after level II. Each word stays in this part of the pipeline for 56 clocks, as in radix 8.
- **(c) The additions.** Radix 8 needs a tower of 24 adders in one clock. Radix 2³ takes the same 24 additions in steps of 2, 4 and 6.

What is true for one butterfly is true for all of them:

<img src="figures/20-adders-at-work.svg" width="960" height="534" alt="Bars for the adders of both pipelines over 64 clocks. Radix 8 uses 384 of 3072 possible additions, radix 2 cubed 384 of 768.">

**Figure 20.** Why radix 2³ needs four times fewer adders. The solid area is the work, 384 complex additions per transform in both pipelines. Radix 8 needs all 24 adders of a stage in the same clock, when the three bits of its digit are 1 1 1. Radix 2³ does the additions of level I whenever the first bit is 1, at 1 0 0, 1 0 1, 1 1 0 and 1 1 1. The work spreads over half of all clocks, and 2 adders do what 8 did before.

There is a second gain. In a delay-feedback stage the results pass from the delay through the butterfly and back into the delay. The last stage has delays of one register, so its complete butterfly must settle within one clock. In R8SDF this is a chain of three additions and a $`W_8`$ rotation. In R2³SDF it is one addition.

The radix-2² member of this family, a 64-point R2²SDF pipeline without multipliers, computes the FFT of the Bartlett spectral density estimator in [18].

### 4.5 The memory-based radix-2³ processor

The last step is to put the open butterfly into the memory-based processor.

<img src="figures/21-memory-radix-2-3.svg" width="960" height="640" alt="The memory-based radix-2 cubed processor at clock 3 with the open butterfly between the rotators, and the passes and clocks for N = 64 to 4096.">

**Figure 21.** The memory-based radix-2³ processor.

- **(a)** The processor for $`N=64`$ at the same clock as in Figure 9. Memory, bank map, rotators, the seven multipliers and the 16 clocks are unchanged. Only the order inside a group is new: slot $`m`$ now returns the result whose $`k_0`$ is $`m`$ with its three bits reversed, and the exponents follow this order.
- **(b)** With eight words per clock the open butterfly is not cheaper than the closed one. What it gives is freedom. **The first freedom is the length.** If $`\log_2 N\,`$ is not a multiple of three, one or two address bits are left for the last pass, and the butterfly stops after level I or level II. So the same machine transforms every power of two. The bank map needs one small extension: a last digit of one bit is multiplied by 4, and a last digit of two bits by 2, before the digits are added.

<a id="film-11"></a>

<img src="figures/film-11-memory-radix-2-3.svg" width="960" height="560" alt="Film: the memory-based processor with the open butterfly. Eight words meet in pairs at the levels I, II and III in every clock.">

**Film 11.** The memory-based radix-2³ processor. Memory, banks and rotators are those of Film 7. Inside the butterfly the eight words now meet in pairs, three times in each clock: 4, 2 and 1 lines apart. The dials show that the rows come in the order of the reversed bits.

**The second freedom is the number of words per clock.** A closed radix-8 butterfly always needs eight words at once. The open butterfly can be folded once more, level by level.

<img src="figures/22-words-per-clock.svg" width="960" height="560" alt="The open butterfly for 8, 4, 2 and 1 words per clock, with the number of adders, multipliers, rotators, registers, banks and clocks of each version.">

**Figure 22.** The same processor with $`P=8,4,2`$ and 1 words per clock. Half the words need half the banks and, down to $`P=2`$, half the adders, and the adders stay busy in every clock. The version with $`P=1`$ is a small R2³SDF pipeline with delays of 4, 2 and 1 words that is used again in every pass. The last row gives a conflict-free bank map for each version; for $`P=2`$ it is the parity of the address bits.

Now there are two kinds of interim results, those between two passes and those between two levels. They wait in different places:

<a id="figure-23"></a>

<img src="figures/23-between-recall-and-store.svg" width="960" height="600" alt="The eight words at the addresses 3 to 59 between recalling and storing for 8, 4, 2 and 1 words per clock. The same twelve small butterflies take 1, 3, 7 and 15 clocks, and the interim results between the levels wait up to 6 clocks in registers.">

**Figure 23.** One butterfly of stage 1 in the four versions of Figure 22.

- **Between two passes** a word rests in the memory (thin line). An orange ring is an access: the word is recalled or stored.
- **Between two levels** it stays inside the butterfly (broad bar) and waits a few clocks in a register. With 8 words per clock nothing has to wait, because all three levels work in the same clock. With 4, 2 and 1 words per clock there are 4, 6 and 7 registers for this.
- **The twelve small butterflies are the same** in all four panels. They take 1, 3, 7 or 15 clocks. Panel (d) is Figure 19 (b) with the delays 4, 2, 1 in place of 32, 16, 8.
- **One access serves three levels.** In every pass a word is recalled once and stored once, as in radix 8. A processor that makes only one radix-2 level per pass needs three times as many passes and accesses.

<a id="film-12"></a>

<img src="figures/film-12-one-word.svg" width="960" height="560" alt="Film: one word per clock leaves a memory of 64 words, runs through loops of 4, 2 and 1 registers and returns to its address.">

**Film 12.** The smallest version, $`P=1`$: the memory of Film 7 and the arches of Film 9 in one machine.

- **One word per clock** leaves its address, runs through delays of 4, 2 and 1 registers and is back at the same address 7 clocks later.
- **One butterfly** of Film 11 takes 8 clocks here. The transform takes $`2\cdot 64+7=135`$ clocks, with 6 adders and one full multiplier.

This makes it possible to fit the processor to the task. A transform takes $`\lceil\log_8N\rceil\,N/P\,`$ clocks. To follow a stream of one sample per clock it must finish within $`N\,`$ clocks, so

```math
P\ \ge\ \lceil\log_8 N\rceil .
```

For $`N=4096`$ four words per clock are enough: 12 adders and 4 full multipliers, instead of the 24 adders and 7 multipliers of the radix-8 butterfly.

<a id="signal"></a>

### 4.6 A signal on its way through the processor

Most films so far show *where* every word is. The next ones also show *what* it is. The signal is that of Film 2, the sum of two complex tones: one at $`k=11`$ with the size 1 and one at $`k=38`$ with the size 0.6. In these films every radix-2 level is scaled by $`1/\sqrt2`$. Then no part of the machine changes the *energy*, the sum of the squared sizes of all 64 words. The transform only moves it from word to word, and this is what you see.

What to look for in [Film 1](#film-1) at the top of this page:

- **Loading.** Every sample falls into the bank that belongs to its address. All pillars are low, and the two tones cannot be seen.
- **Clocks 0 to 7.** Eight words take off from a diagonal, one from each bank. The read rotator brings them into the order of the butterfly's legs. Under the arches the pairs are added and subtracted. The flags show the rotations, and the write rotator sends the words home. Two of them come back high, six come back flat.
- **Clocks 8 to 15.** A whole row takes off in every clock. Six of the eight rows are flat. In clock 11 the eight words of row 3 become one tower, $`X[38]`$. In clock 14 the eight words of row 6 become $`X[11]`$.

<img src="figures/24-memory-after-every-clock.svg" width="960" height="852" alt="Seventeen small landscapes: the memory after loading and after each of the sixteen clocks. 64 low pillars, then two rows of eight high pillars, then two towers.">

**Figure 24.** The memory of Film 1 after every clock.

- **(a)** The 64 samples have sizes between 0.4 and 1.6.
- **(b) Stage 1** finds $`k_0`$, the lower three bits of the frequency. Because $`11=3+8\cdot 1`$ and $`38=6+8\cdot 4`$, only the rows with $`k_0=3`$ and $`k_0=6`$ get energy. They are the rows 6 and 3, since the row number is $`k_0`$ with its bits reversed.
- **(c) Stage 2** finds $`k_1`$, the upper three bits, and gathers each row in one word. The address of a tower is its frequency with the six bits reversed: $`52=(110\,100)_2`$ holds $`X[11]`$ with $`11=(001\,011)_2`$, and $`25=(011\,001)_2`$ holds $`X[38]`$ with $`38=(100\,110)_2`$.

**Who sends every word to the right place at the right time?** A counter with four bits.

<a id="film-13"></a>

<img src="figures/film-13-four-bits.svg" width="960" height="690" alt="Film: a counter of four bits stands above the processor. The first bit chooses the address rule of the banks. Each of the other three bits switches one layer of the read rotator, which turns eight lanes by 4, 2 or 1. In every clock eight words arrive in the order of the butterfly's legs.">

**Film 13.** The four bits and the parts that they control. The numbers on the words are their addresses.

- **The stage bit** chooses between two address rules. In stage 1 bank $`j`$ opens the row $`(j-b)\bmod 8`$, in stage 2 every bank opens the row $`b`$. The same bit sets all twiddle exponents to 0 in stage 2.
- **The other three bits**, $`b_2`$, $`b_1`$ and $`b_0`$, are the number $`b`$ of the butterfly. Each of them switches one layer of the rotator. If the bit is 1, the layer turns the eight lanes by 4, 2 or 1. If it is 0, the lanes go straight on. Together they turn by $`b`$, and every word arrives at its leg.
- **The flags** are the twiddle exponents $`b\,k_0`$. They come from the same three bits.
- **The way back** needs nothing new: the write rotator turns by $`b`$ in the other direction. The film shows it as a flight.

In Verilog these rules are four lines. No table of addresses is stored anywhere:

<!-- control -->
```verilog
wire [2:0] leg  = j[2:0] - b;                         // the leg whose word lies in bank j
wire [2:0] row  = !run ? n[5:3] : stage ? b : leg;    // the row that bank j opens
wire [2:0] from = m[2:0] + b;                         // read rotator: leg m comes from bank m + b
wire [5:0] e    = stage ? 6'd0 : b * k0;              // the exponent of its twiddle factor
```
<!-- end of control -->

**What happens between two clock edges?** Here is clock 3 once more, stretched to half a minute:

<a id="film-14"></a>

<img src="figures/film-14-slow-motion.svg" width="960" height="756" alt="Film: eight words as arrows pass the three levels of the open butterfly. Each arrow has a blue part for the tone at k = 11 and a purple part for the tone at k = 38. Level I separates the colours, level II leaves four arrows, level III two. A bar below shows that the energy stays the same.">

**Film 14.** Eight words in the open butterfly. Every word is an arrow. Since the signal is a sum of two tones, every arrow has two parts: blue for $`k=11`$ and purple for $`k=38`$.

- **Level I finds the lowest bit of the frequency.** It adds and subtracts words that lie 32 samples apart, four lines in the picture. A tone with an odd $`k\,`$ has opposite values there, a tone with an even $`k\,`$ equal ones. So the blue parts cancel in the four sums, and the purple parts cancel in the four differences. Now every word belongs to one tone.
- **Level II and level III** find the next two bits in the same way. The rotations before them, $`-j`$ and $`W_8`$, turn the arrows until each pair is parallel or opposite again. Four words are left, then two.
- **The twiddle factors** turn these two by $`18/64`$ and $`9/64`$ of a circle.
- **The clock edge** stores all eight words at the addresses they came from. The energy bar has the same length from the first to the last step. Only its number of pieces falls, from 8 to 2.

**And in the pipeline?** The same signal, one sample per clock:

<a id="film-15"></a>

<img src="figures/film-15-pipeline-in-3d.svg" width="960" height="668" alt="Film: samples come in as pillars and move through loops of 32, 16, 8, 4, 2 and 1 registers. At six arches two words meet and are added and subtracted. Two words carry flags: word 19 becomes zero, word 52 grows into the tower X[11].">

**Film 15.** The R2³SDF pipeline of Film 9 in 3D. The same 64 samples come in again and again.

- **The loops** are the delays of 32, 16, 8, 4, 2 and 1 registers. The arch at a loop is its small butterfly, and the number in the arch is the clock bit that controls it. When the bit is 1, the word at the end of the loop meets the word that comes in.
- **Two words carry a flag.** Word 19 is zero after level III, because it belongs to $`k_0=2`$, and the signal has no such tone. Word 52 grows at every level from the second on and leaves the pipeline as $`X[11]`$.
- **Compare it with Film 1.** There the words rest, and only eight of them move in a clock. Here all words move on in every clock. The memory shows both towers at the end of the transform; the pipeline gives them out one after the other, $`X[38]`$ in clock 24 and $`X[11]`$ in clock 51.

---

<a id="part-5"></a>

## 5. The differences

### 5.1 What every step keeps and what it changes

| Step | Stays the same | Changes |
|---|---|---|
| flow graph → pipeline | the stages, the butterfly, the twiddle factors | the $`N/8`$ butterflies of a stage become one; lines become clocks; leg distances become delays |
| pipeline → memory-based | the butterfly, the twiddle factors, a storage of about $`N\,`$ words | $`\nu\,`$ butterflies become one; delays become addresses, so interim results rest and no longer move; the stream becomes passes; new parts are the bank map and the rotators |
| radix 8 → radix 2³ | every addition, every rotation, the storage | one unit of 24 adders becomes three levels with interim results between them; the levels can be folded, used in part, and spread over time |

<img src="figures/25-timetables.svg" width="960" height="806" alt="The 64 lines of the flow graph with the clock as horizontal axis, for R8SDF, R2 cubed SDF, R8MDC and three memory-based processors. The butterflies are the same, only their clocks differ.">

**Figure 25.** One flow graph, six timetables: every clock of every machine in one picture. Each panel has the 64 lines of Figure 4 or Figure 17, with the clock running to the right. A comb stands at the clock in which its butterfly works. A line starts when its word arrives and ends when its result leaves.

- **The combs are the same** in all machines of one radix. Only their clocks differ. This is what folding does.
- **A pipeline with one word per clock** draws a parallelogram: every word stays for 63 clocks. In a stream the next transform fits exactly behind it, so no register is ever empty.
- **A memory-based processor** draws a rectangle: all 64 words are there from the first clock. The width is the time for one transform. With 8 instead of 4 words per clock it is about half as long.

### 5.2 Radix 8 against radix 2³

| | Radix 8 | Radix 2³ |
|---|---|---|
| Unit that is folded | a butterfly with 24 complex adders | a level with 2 complex adders |
| Bits of $`k\,`$ found at a time | 3 | 1 |
| Rotations | $`W_N`$ after every stage, $`-j`$ and $`W_8`$ hidden in the butterfly | $`-j`$ after level I, powers of $`W_8`$ after level II, $`W_N`$ after level III |
| Work for $`N=64`$ | 384 additions, 48 twiddles, 32 $`W_8`$ rotations | the same |
| Control of the pipeline | octal digit is 7 | bit is 1 |
| Pipeline with 1 word per clock | $`24\nu\,`$ adders, 12.5 % at work | $`6\nu\,`$ adders, 50 % at work |
| Shortest feedback loop | three additions and one $`W_8`$ rotation | one addition |
| Pipeline with adders always busy | 8 words per clock | 2, 4 or 8 words per clock |
| Memory-based, words per clock | 8 | 8, 4, 2 or 1 |
| Transform length | $`N=8^{\nu}`$ | any power of two |
| Output order | octal digits reversed | bits reversed |

In one sentence: radix 2³ does not save operations against radix 8, it saves hardware that would stand idle.

### 5.3 All numbers

The numbers are for $`N=64`$; the rule for $`N=8^{\nu}`$ stands in brackets where it depends on $`N\,`$. $`P\,`$ is the number of words per clock. *Adders* are complex adders, *at work* is the part of the clocks in which they compute, *words* are registers and memory together, and *clocks* are counted per transform in a continuous run.

<!-- numbers -->
| Design | P | Adders | At work | $`W_8`$ rotators | Full multipliers | Words | Clocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| R8SDF | 1 | 48 $`(24\nu)`$ | 12.5 % | 4 $`(2\nu)`$ | 1 $`(\nu-1)`$ | 63 $`(N-1)`$ | 64 $`(N)`$ |
| R8MDC | 8 | 48 $`(24\nu)`$ | 100 % | 4 $`(2\nu)`$ | 7 $`(7\nu-7)`$ | 56 $`(N-8)`$ | 8 $`(N/8)`$ |
| memory, radix 8 | 8 | 24 | 100 % | 2 | 7 | 64 $`(N)`$ | 16 $`(\nu N/8)`$ |
| R2³SDF | 1 | 12 $`(6\nu)`$ | 50 % | 2 $`(\nu)`$ | 1 $`(\nu-1)`$ | 63 $`(N-1)`$ | 64 $`(N)`$ |
| R2³MDC | 2 | 12 $`(6\nu)`$ | 100 % | 4 $`(2\nu)`$ | 2 $`(2\nu-2)`$ | 62 $`(N-2)`$ | 32 $`(N/2)`$ |
| R2³MDC | 4 | 24 $`(12\nu)`$ | 100 % | 4 $`(2\nu)`$ | 4 $`(4\nu-4)`$ | 60 $`(N-4)`$ | 16 $`(N/4)`$ |
| memory, radix 2³ | 8 | 24 | 100 % | 2 | 7 | 64 $`(N)`$ | 16 $`(\nu N/8)`$ |
| memory, radix 2³ | 4 | 12 | 100 % | 2 | 4 | 68 $`(N+4)`$ | 32 $`(\nu N/4)`$ |
| memory, radix 2³ | 2 | 6 | 100 % | 2 | 2 | 70 $`(N+6)`$ | 64 $`(\nu N/2)`$ |
| memory, radix 2³ | 1 | 6 | 50 % | 1 | 1 | 71 $`(N+7)`$ | 128 $`(\nu N)`$ |
<!-- end -->

R2³MDC is the radix-2³ version of the commutator pipeline of section 2.3 [6]; with 8 words per clock it has the same adders, full multipliers and registers as R8MDC. A continuous stream needs a second memory of $`N\,`$ words in the memory-based designs. A single transform takes 1, 3 or 7 clocks more than the table says for $`P=4`$, 2 or 1 (Figure 22), because the last words are still in the registers of the folded butterfly.

<img src="figures/26-comparison.svg" width="960" height="566" alt="Two logarithmic charts for N = 512: complex adders and full multipliers against words per clock. The designs lie on lines of equal adder use: 12.5, 50 and 100 percent.">

**Figure 26.** All designs for $`N=512`$ in one picture. A point further to the left on the same line is the same design idea, folded further.

- **(a)** In the adders there are only three lines. R8SDF stands alone at 12.5 %. The one-word versions of radix 2³ share the 50 % line. All others use their adders in every clock.
- **(b)** The multipliers do not depend on the radix, only on the kind of machine. In a memory-based processor they rest during the last pass, so its line lies higher.

### 5.4 Which one to use

| Task | Design | For $`N=4096`$ |
|---|---|---|
| stream with 1 word per clock, least memory | R2³SDF | 24 adders, 3 full multipliers, 4095 words |
| the same stream, fewest adders | memory-based radix 2³ with $`P=4`$ | 12 adders, 4 full multipliers, two memories of 4096 words |
| stream with 2, 4 or 8 words per clock | R2³MDC, or R8MDC for 8 words | 24, 48 or 96 adders; 6, 12 or 21 full multipliers; about 4090 words |
| low data rate, or many transform lengths on one machine | memory-based radix 2³ with $`P=1`$ or 2 | 6 adders, 1 or 2 full multipliers, 4096 words |
| one block as fast as one butterfly allows | memory-based with $`P=8`$; closed and open butterfly are equal, only the open one accepts lengths other than $`8^{\nu}`$ | 24 adders, 7 full multipliers, 2048 clocks |

Radix 2⁴ opens a radix-16 butterfly in the same way. For 256, 2048 or 4096 points its pipeline needs one full multiplier less than radix 2³. The [sister page](https://github.com/VKHS/Memory-Based-FFT-Radix-2-to-the-Fourth#family) compares the two for more lengths.

### 5.5 The same machines in published designs

These architectures at work in processors that the author of this page has published:

| Processor | Its transform | On this page |
|---|---|---|
| power spectrum and bispectrum estimator for biomedical signals [12] | memory-based FFT, radix 8, 512 points, eight banks | section 3.5 |
| Welch estimator without multipliers [13] | memory-based FFT, radix 2², 128 points, scalable | sections 3 and 4.5 |
| Bartlett estimator with an R4MDC FFT [14] | pipelined FFT, multi-path delay commutator, radix 4 | section 2.3 |
| Bartlett estimator without multipliers [18] | pipelined FFT, single-path delay feedback, radix 2², 64 points | section 4.4 |
| DCT processor for IoT devices [15] | pipelined DCT | section 2 |
| low-power DCT processor [16] | memory-based DCT | section 3 |
| 2D-DCT processor [17] | rows and columns on one modified Loeffler engine | section 3.1 |

---

<a id="part-6"></a>

## 6. The machines in Verilog

The folder [`rtl/`](rtl) holds the machines of Figure 1 and of the films as synthesizable Verilog for $`N=64`$. They follow the simulated models clock by clock: every register holds the word that the films show. All machines share the same butterfly and the same multiplier, so they all give the same bits. The R2³MDC pipeline and the memory-based processors with 2 and 4 words per clock exist only as models.

| | Flow graph | Pipeline | Memory-based |
|---|---|---|---|
| Radix 8 | [`fft64_r8_flow_graph`](rtl/radix8/fft64_r8_flow_graph.v) | [`fft64_r8_pipeline`](rtl/radix8/fft64_r8_pipeline.v), R8SDF<br>[`fft64_r8_pipeline_mdc`](rtl/radix8/fft64_r8_pipeline_mdc.v), R8MDC | [`fft64_r8_memory`](rtl/radix8/fft64_r8_memory.v) |
| Radix 2³ | [`fft64_r23_flow_graph`](rtl/radix2_3/fft64_r23_flow_graph.v) | [`fft64_r23_pipeline`](rtl/radix2_3/fft64_r23_pipeline.v), R2³SDF | [`fft64_r23_memory`](rtl/radix2_3/fft64_r23_memory.v), 8 words per clock<br>[`fft64_r23_memory_1`](rtl/radix2_3/fft64_r23_memory_1.v), 1 word per clock |

### 6.1 Three scenarios, five crucial parts

Five parts of the code decide what kind of machine it is. They have the numbers [1] to [5] in every file. At each of them a comment compares the three scenarios, and an arrow marks the one that you are reading:

```verilog
// [1] WHERE AN INTERIM RESULT WAITS
//     flow graph    on a wire        stage 2 takes C[a] in the same clock
//     pipeline      in a belt        place[i] <= place[i-1]: every word moves in every clock
//  => memory-based  at an address    word[wa] <= d: the word rests until it is recalled
```

<img src="figures/27-verilog-three-machines.svg" width="960" height="793" alt="Small drawings of the radix-8 flow graph, pipeline and memory-based processor with the numbers 1 to 5, and below them the Verilog lines of each machine for the five crucial parts.">

**Figure 27.** The same five places in three machines, in the hardware and in the code.

- **[1] Where an interim result waits.** This is the heart of the difference. On a wire it does not wait at all. In a pipeline the assignment `place[i] <= place[i-1]` moves every word in every clock. In a memory `word[wa] <= d` stores a word once, and `word[ra]` recalls it when the address comes back.
- **[2] How the eight words meet.** The port list of the same butterfly shows it. The flow graph connects lines, the pipeline connects the ends of its delays and the input, and the memory-based processor computes an address for every bank.
- **[3] How many butterflies there are.** The flow graph builds them in a loop. The pipeline has one per stage and the signal `work`. The memory-based processor has only one, and it works in every clock.
- **[4] Where the twiddle factor comes from.** The product $`k_0n_0`$ is a constant in the flow graph. In the pipeline it is made from the clock, in the memory-based processor from the number of the butterfly.
- **[5] What one more register changes.** The parameter `PIPE` puts registers behind the multipliers, for a faster clock. In the flow graph nothing else changes. In the pipeline the counter of stage 2 runs behind. In the memory-based processor stage 2 has to wait for the last result, as described in section 3.5.

<details>
<summary>The five parts as text</summary>

```verilog
// [1] Where an interim result waits
// flow graph, radix8/fft64_r8_flow_graph.v: on a wire
wire [CW-1:0] C [0:63];

// pipeline, parts/delay.v: in a belt: every word moves
place[0] <= in;
for (i = 1; i < D; i = i + 1)
    place[i] <= place[i-1];

// memory-based, parts/bank.v: at an address: the word rests
assign q = word[ra];
always @(posedge clk)
    if (we) word[wa] <= d;
```

```verilog
// [2] How the eight words of a butterfly meet
// flow graph, radix8/fft64_r8_flow_graph.v: by the wiring: 8 lines apart
butterfly8 #(.WL(WL)) stage_1 (
    .x0(x[b]),    .x1(x[8+b]),
    .x2(x[16+b]), .x3(x[24+b]), ...

// pipeline, radix8/r8_stage.v: by waiting: seven old words and a new one
butterfly8 #(.WL(WL)) bf (
    .x0(old[1]), .x1(old[2]), ...
    .x6(old[7]), .x7(in),

// memory-based, radix8/fft64_r8_memory.v: by addresses: one word from each bank
wire [2:0] leg = j[2:0] - b;
wire [2:0] row = !run ? n[5:3] :
                 stage ? b : leg;
```

```verilog
// [3] How many butterflies there are
// flow graph, radix8/fft64_r8_flow_graph.v: 16, all in the same clock
for (b = 0; b < 8; b = b + 1) ...
    butterfly8 #(.WL(WL)) stage_1 ( ...
    butterfly8 #(.WL(WL)) stage_2 ( ...

// pipeline, radix8/r8_stage.v: 2, each works in one of eight clocks
wire work = (digit == 3'd7);
assign out = work ? y[0] : old[1];

// memory-based, radix8/fft64_r8_memory.v: 1, it works in every clock
butterfly8 #(.WL(WL)) the_only_one (
    .x0(x[0]), .x1(x[1]), .x2(x[2]), ...
```

```verilog
// [4] Where the twiddle factor comes from
// flow graph, radix8/fft64_r8_flow_graph.v: 48 multipliers, constant exponents
localparam integer K0 = a / 8;
localparam integer N0 = a % 8;
localparam integer E  = K0 * N0;

// pipeline, radix8/fft64_r8_pipeline.v: 1 multiplier, the clock gives the exponent
wire [5:0] a  = t - 6'd56;
wire [2:0] k0 = a[5:3];
wire [2:0] n0 = a[2:0];
wire [5:0] e  = k0 * n0;

// memory-based, radix8/fft64_r8_memory.v: 7 multipliers, the butterfly number gives it
wire [2:0] k0 = m[2:0];
wire [5:0] e  = stage ? 6'd0 : b * k0;
```

```verilog
// [5] What one more register changes
// flow graph, radix8/fft64_r8_flow_graph.v: nothing else
delay #(.W(CW), .D(PIPE)) pipe ( ...
    .in(B[a]), .out(C[a]));

// pipeline, radix8/fft64_r8_pipeline.v: the clock of stage 2 runs behind
wire [5:0] t2 = t - LATE;
... .digit(t2[2:0]), .in(C), ...

// memory-based, radix8/fft64_r8_memory.v: stage 2 starts later
localparam [3:0] LAST = 4'd7 + PIPE[3:0];
... else if (c != LAST) begin
    c <= c + 4'd1;
```
</details>

### 6.2 From radix 8 to radix 2³

Each radix-2³ file is its radix-8 partner with a few lines changed.

<img src="figures/28-verilog-radix-2-3.svg" width="960" height="630" alt="Small drawings of the radix-2 cubed flow graph, pipeline and memory-based processor, and below them the Verilog lines that go and the lines that come when the radix-8 butterfly is opened.">

**Figure 28.** The lines that go (−) and the lines that come (+) when the butterfly is opened.

- **[3] The butterfly.** One block `butterfly8` becomes three levels. In the pipeline the test "the digit is 7" becomes three tests of one bit each: `digit[2]`, `digit[1]` and `digit[0]`.
- **[1] The delays.** Seven delays of `D` words become three delays of `4*D`, `2*D` and `D` words. The flow graph and the memory keep their storage as it is.
- **[4] The twiddle factors** are the same. Only their order changes, because the open butterfly gives its results in the order of the reversed bits.

The smallest processor, [`fft64_r23_memory_1`](rtl/radix2_3/fft64_r23_memory_1.v), puts both ideas into one file. Its memory holds the interim results between the stages, and its butterfly is the module [`r23_stage`](rtl/radix2_3/r23_stage.v) that is also stage 2 of the pipeline.

### 6.3 Word 19 in the simulation

Follow one word through the three machines: it comes in as the sample $`x[19]`$, becomes the interim result $`A[2,3]`$ and leaves as the result $`X[26]`$. In the waveforms the three scenarios have three shapes.

<a id="figure-29"></a>

<img src="figures/29-verilog-waveforms.svg" width="960" height="900" alt="Waveforms of the radix-8 machines. In the flow graph word 19 is a column in clock 0. In the pipeline it is a staircase from clock 59 to clock 82. In the memory-based processor it is a bar: one address holds the sample, then the interim result, then the result.">

**Figure 29.** Word 19 in the waveforms of the simulation, with `PIPE = 0`. The number in a cell is the line of the word. The round numbers are the crucial parts of section 6.1.

- **A column.** In the flow graph all signals hold the word in the same clock, from `x[19]` to `y[19]`.
- **A staircase.** In the pipeline butterfly 1 makes the interim result in clock 59. Then one register after the other holds it, until butterfly 2 takes it from `gate[4]` in clock 79.
- **A bar.** In the memory-based processor the butterfly makes it in clock 67, and row 2 of bank 5 holds it from clock 68 to clock 74. The same place holds the sample before and the result afterwards. This machine loads 64 samples first, so clock 3 of [Film 7](#film-7) is clock 67 here.

The same picture opens in a waveform viewer:

```bash
sudo apt install iverilog gtkwave
make wave                       # simulates and writes build/fft64.vcd
gtkwave tb/word-19.gtkw         # opens it with the signals of Figure 29
```

GTKWave then shows the name of every word in place of its value, and word 19 in blue. The names are the lines of the flow graph: `A[19]` is $`A[2,3]`$, and `C[19]` is the same word behind its twiddle factor. In any other viewer, clock $`t`$ ends with the rising edge at $`45+10\,t`$ ns.

### 6.4 What the synthesizer makes of them

The tool is Yosys 0.33 for a Xilinx 7-series FPGA, with 16-bit samples, 23-bit words and `PIPE = 0`. Another synthesizer gives other numbers, so compare the machines with each other. Yosys does not place and route the design, so there is no clock frequency here. A complex multiplier takes four DSP blocks. The clocks are those of the transform alone; the memory-based machines need 64 more to load the next samples, unless they get a second memory (section 3.5).

<!-- synthesis -->
| Machine | DSP blocks | Lookup tables | of these as storage | Flip-flops | Carry chains (CARRY4) | Clocks per transform |
|---|---:|---:|---:|---:|---:|---:|
| Radix 8, flow graph | 192 | 18768 | 0 | 0 | 6816 | 1 |
| Radix 2³, flow graph | 192 | 18768 | 0 | 0 | 6816 | 1 |
| Radix 8, pipeline R8SDF | 4 | 3157 | 322 | 335 | 789 | 64 |
| Radix 2³, pipeline R2³SDF | 4 | 2049 | 184 | 151 | 297 | 64 |
| Radix 8, pipeline R8MDC | 28 | 4171 | 460 | 286 | 921 | 8 |
| Radix 8, memory-based, 8 words per clock | 28 | 4178 | 192 | 13 | 548 | 16 |
| Radix 2³, memory-based, 8 words per clock | 28 | 4213 | 192 | 13 | 548 | 16 |
| Radix 2³, memory-based, 1 word per clock | 4 | 1221 | 110 | 154 | 166 | 135 |
<!-- end of synthesis -->

- **The two flow graphs are the same hardware**, down to the last lookup table. Opening the butterfly saves nothing as long as nothing is folded.
- **In the pipeline it pays off.** Radix 2³ needs a third fewer lookup tables and less than half of the carry chains of radix 8, because its adders work in half of the clocks and not in one of eight.
- **With eight words per clock** the memory-based processors are equal again. With one word per clock the open butterfly gives the smallest machine of all.
- **The price of the memory** is hidden in the lookup tables. Almost half of them are the read rotator and the write rotator, which choose one of eight words for each of eight lanes.

### 6.5 How it is tested

The testbench [`tb/tb_fft64.v`](tb/tb_fft64.v) sends the same eight transforms through all eight machines: noise, two tones, and the largest inputs that 16 bits can hold. It compares every result bit by bit with a reference written in Python integers. A second testbench writes out every register and every memory word at every clock, and the test compares them with the models of this page. The results differ from numpy's FFT by a noise that lies 79 to 82 dB below the signal. The word length inside is the word length of the samples plus 7 bits. The FFT needs 6 bits for its growth, and a word that is turned by 45° can need one more.

```bash
sudo apt install iverilog       # Icarus Verilog
make sim                        # all machines, bit by bit
make sim PIPE=3 SHELF=1 GAPS=1  # with registers, with shelves as delays, with pauses in the input
```

---

<a id="part-7"></a>

## 7. Run it yourself

```bash
pip install numpy pytest
python -m pytest tests          # all machines against numpy's FFT, all tables of this page
python -m models.costs          # the table of section 5.3 for N = 64, 512 and 4096
python -m models.traces         # writes the clock-by-clock tables in traces/

pip install fonttools brotli uharfbuzz
python -m drawing.build         # draws all figures and films again

make sim                        # the Verilog machines, needs Icarus Verilog
make lint synth                 # strict check and resources, need Verilator and Yosys
```

| Folder | Content |
|---|---|
| [`models/`](models) | the flow graphs, the pipelines (R8SDF, R8MDC, R2³SDF, R2³MDC) and the memory-based processors, simulated clock by clock; [`fixed_point.py`](models/fixed_point.py) is the bit-exact reference for the Verilog |
| [`rtl/`](rtl) | the machines in Verilog: [`radix8/`](rtl/radix8), [`radix2_3/`](rtl/radix2_3) and the [`parts/`](rtl/parts) that they share |
| [`tb/`](tb) | the testbenches, the test vectors, the signal list for GTKWave and the synthesis script with its results |
| [`traces/`](traces) | complete tables for $`N=64`$: every word, address, bank, slot and twiddle exponent at every clock, for eight machines |
| [`figures/`](figures) | the 29 figures and the 15 films; every one is an SVG file that also works on slides and web pages. A program that cannot play a film shows one clock of it |
| [`clock-by-clock.html`](clock-by-clock.html) | all films on one page, with buttons to stop and to go one clock forward or back |
| [`drawing/`](drawing) | the scripts that draw the figures and films from the models; the typeface is IBM Plex (SIL Open Font License) |
| [`tests/`](tests) | flow graphs for $`N=8`$ to 4096, pipelines for 64 to 4096, and memory-based processors for all powers of two from 8 to 4096 with 1, 2, 4 and 8 words per clock; the place and the value of every word in the films and the waiting time of every interim result; the Verilog machines, if Icarus Verilog is installed |

## References

**The FFT and its hardware**

1. J. W. Cooley, J. W. Tukey, "An algorithm for the machine calculation of complex Fourier series," *Mathematics of Computation*, 1965. [doi:10.1090/S0025-5718-1965-0178586-1](https://doi.org/10.1090/S0025-5718-1965-0178586-1)
2. G. D. Bergland, "A fast Fourier transform algorithm using base 8 iterations," *Mathematics of Computation*, 1968. [doi:10.1090/S0025-5718-1968-0226899-X](https://doi.org/10.1090/S0025-5718-1968-0226899-X)
3. E. H. Wold, A. M. Despain, "Pipeline and parallel-pipeline FFT processors for VLSI implementations," *IEEE Transactions on Computers*, 1984. [doi:10.1109/TC.1984.1676458](https://doi.org/10.1109/TC.1984.1676458)
4. S. He, M. Torkelson, "A new approach to pipeline FFT processor," *International Conference on Parallel Processing (IPPS)*, 1996. [doi:10.1109/IPPS.1996.508145](https://doi.org/10.1109/IPPS.1996.508145)
5. S. He, M. Torkelson, "Designing pipeline FFT processor for OFDM (de)modulation," *URSI International Symposium on Signals, Systems, and Electronics (ISSSE)*, 1998. [doi:10.1109/ISSSE.1998.738077](https://doi.org/10.1109/ISSSE.1998.738077)
6. M. Garrido, J. Grajal, M. A. Sánchez, O. Gustafsson, "Pipelined radix-2ᵏ feedforward FFT architectures," *IEEE Transactions on VLSI Systems*, 2013. [doi:10.1109/TVLSI.2011.2178275](https://doi.org/10.1109/TVLSI.2011.2178275)
7. M. Garrido, "A survey on pipelined FFT hardware architectures," *Journal of Signal Processing Systems*, 2022. [doi:10.1007/s11265-021-01655-1](https://doi.org/10.1007/s11265-021-01655-1)
8. M. C. Pease, "Organization of large scale Fourier processors," *Journal of the ACM*, 1969. [doi:10.1145/321526.321536](https://doi.org/10.1145/321526.321536)
9. D. Cohen, "Simplified control of FFT hardware," *IEEE Transactions on Acoustics, Speech, and Signal Processing*, 1976. [doi:10.1109/TASSP.1976.1162854](https://doi.org/10.1109/TASSP.1976.1162854)
10. L. G. Johnson, "Conflict free memory addressing for dedicated FFT hardware," *IEEE Transactions on Circuits and Systems II*, 1992. [doi:10.1109/82.142032](https://doi.org/10.1109/82.142032)
11. B. G. Jo, M. H. Sunwoo, "New continuous-flow mixed-radix (CFMR) FFT processor using novel in-place strategy," *IEEE Transactions on Circuits and Systems I*, 2005. [doi:10.1109/TCSI.2005.846667](https://doi.org/10.1109/TCSI.2005.846667)

<a id="author-papers"></a>

**Papers by the author of this page**

12. A. Khalili Sadaghiani, B. Forouzandeh, "High-performance power spectral/bispectral estimator for biomedical signal processing applications using novel memory-based FFT processor," *Integration*, 2024. [doi:10.1016/j.vlsi.2024.102241](https://doi.org/10.1016/j.vlsi.2024.102241)
13. A. Khalili Sadaghiani, S. Sheikhaei, B. Forouzandeh, "Low complexity multiplierless Welch estimator based on memory-based FFT," *Journal of Circuits, Systems and Computers*, 2022. [doi:10.1142/S0218126622200031](https://doi.org/10.1142/S0218126622200031)
14. A. Khalili Sadaghiani, S. Sheikhaei, "Hardware implementation of high speed Bartlett spectral density estimator based on R4MDC FFT," *Iranian Conference on Electrical Engineering (ICEE)*, 2019. [doi:10.1109/IranianCEE.2019.8786645](https://doi.org/10.1109/IranianCEE.2019.8786645)
15. A. Khalili Sadaghiani, B. Forouzandeh, "Novel low-power pipelined DCT processor for real-time IoT applications," *Journal of Real-Time Image Processing*, 2023. [doi:10.1007/s11554-023-01304-9](https://doi.org/10.1007/s11554-023-01304-9)
16. A. Khalili Sadaghiani, B. Forouzandeh, "Low-power hardware-efficient memory-based DCT processor," *Journal of Real-Time Image Processing*, 2022. [doi:10.1007/s11554-022-01243-x](https://doi.org/10.1007/s11554-022-01243-x)
17. A. Khalili Sadaghiani, M. Ghanbari, "An optimized hardware design for high speed 2D-DCT processor based on modified Loeffler architecture," *Iranian Conference on Electrical Engineering (ICEE)*, 2019. [doi:10.1109/IranianCEE.2019.8786608](https://doi.org/10.1109/IranianCEE.2019.8786608)
18. A. Khalili Sadaghiani, S. Sheikhaei, "Hardware-efficient Bartlett spectral density estimator based on optimized R2²FFT processor using CCSSI method," *Journal of Circuits, Systems and Computers*, 2021. [doi:10.1142/S0218126621500237](https://doi.org/10.1142/S0218126621500237)

## Author and citation

This repository is the work of Abdolvahab Khalili Sadaghiani ([ORCID 0000-0003-4870-2768](https://orcid.org/0000-0003-4870-2768)), its only author. If you use its figures, films, models or Verilog code, please cite it:

```bibtex
@misc{KhaliliSadaghiani2026MemoryBasedFFT,
  author = {Khalili Sadaghiani, Abdolvahab},
  title  = {Memory-based {FFT} in radix 2\textsuperscript{3}: from the flow graph to the processor, clock by clock},
  year   = {2026},
  url    = {https://github.com/VKHS/Memory-Based-FFT-Radix-2-Cubed}
}
```

## License

The Verilog code, figures, films, models and texts are free to use under the [MIT License](LICENSE). The typeface files in [`drawing/fonts/`](drawing/fonts) are IBM Plex and stay under their own license, the [SIL Open Font License 1.1](drawing/fonts/OFL.txt).
