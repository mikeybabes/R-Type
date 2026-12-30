# R-Type · Inside the NEC V30

An annotated disassembly of the Irem M72 World parent program. **[Explore the annotated V30 disassembly online](https://mikeybabes.github.io/R-Type/RType_V30.html)** or open **RType_V30.html** locally to explore the code without installing anything. **RType_V30.asm** is the editable GNU assembler source in Intel syntax. The HTML is a snapshot and does not update when you edit the source.

## Follow one enemy from four bytes to the screen

Enter **1B9D7** in the browser. This is a physical address in the interleaved program. The four bytes are FC 06 04 6C. The processor reads two little-endian words.

| Field | Hex | Binary | Meaning |
| --- | --- | --- | --- |
| Distance | 06FC | 0000 0110 1111 1100 | Earliest scroll position for this record |
| Command | 6C04 | 011011 0000000100 | Six family bits and ten parameter bits |
| Family | 1B | 011011 | Select a word at 1B92D + 36 = 1B963 |
| Argument | 004 | 0000000100 | Payload for the selected routine |

At **01FA7** the dispatcher checks the distance. If the record is due, it advances the cursor by four, copies CH into BL, shifts right once and masks BX with 007E. The result is already doubled for a word lookup. CX still carries the original command. The table gives the IP 596D. With CS set to 0040 this lands at **05D6D**.

Click the handler link. The routine saves CX and gives the allocator priority 8010 and IP 59A2. Follow the symbol at **05D71** to **05DA2**, the flight update. The setup routine and the routine run on subsequent frames are different pieces of code.

The dispatcher consumes one record per visit. Several objects can share a threshold. At **1BF1B** the threshold falls from 340A to 32DE, and at **1C483** it falls from 51FD to 4980. A later record must still wait for the preceding one. The event index preserves both reversals.

## Twenty pointers make a flight

Select **Flyer** in the browser. At **19ACE** the game stores twenty pointers and a zero word. The first eight pointers occur twice, then the first four occur once more. That 42-byte list draws on eight distinct movement segments. The flight totals 420 movement steps, displacing the object 420 pixels left and returning it to its original height. The plot shows object motion before scrolling, with positive Y upwards. It stops at the first list terminator. Timing, collisions and subsequent decisions by the caller are outside the plot.

Follow the first pointer to **1B139**. Its eighteen bytes encode sixteen movements and two changes of direction. The net displacement is sixteen pixels left and nine down. **0F9C1** reads these bytes using two cursors. BP+12 selects a word in the route directory and BP+14 selects the current instruction byte in that segment.

| Byte test | Meaning in the interpreter |
| --- | --- |
| Bit 7 set | Store bits 4–0 at BP+16. The increment of CX cancels the decrement in LOOP |
| Bit 7 clear, bit 5 set | Move X one pixel. Bit 6 selects subtraction |
| Bit 7 clear, bit 3 set | Move Y one pixel. Bit 4 selects subtraction |
| Bit 7 clear, bit 2 set | Perform this step and advance to the next list word immediately |
| All bits clear | Spend a movement step without changing position |

For instance, 88 sets direction 08. The byte 60 moves left, and 64 moves left and finishes the segment. **1AA5C** consists of 88 followed by fifteen 60 bytes and a final 64. It has 138 references from the path directory. That count measures stored references, not the number of times it runs in a game.

The directory contains three special speed words at **19E64**, **19EA6** and **19EBA**. F004, F002 and F004 change the step budget to four, two and four respectively. At **0FA2B** a zero word loads the next pointer and sets carry. Compare the red flyer at **05DA2** with the carrier at **05A29**. The caller decides what to do with carry, so the word alone cannot tell us whether an object survives.

### How to read the movement index

The directory at 19A5C–1AA53 contains 1,942 references to 137 distinct segments. Splitting the movement bytes at their end markers yields 153 segments. The other sixteen have no direct reference from this directory. They may have other entry paths. The index preserves them.

For each of the 1,942 segment references, a test ran the original routine and the independent Python movement reader once each with budgets of 1, 2, 4 and 64 steps. All 7,768 comparisons agreed on the resulting 64-byte object record and carry flag. These tests began at the segment entry with cleared coordinates. They do not cover all mid-segment states or caller behaviour.

## A shot starts with two decisions

At **02436** the program builds a rank in RAM 2F2E. The later loop starts at two. Otherwise switch mask 0800 chooses zero or one. The field at BP+1E can add one more, and the result is capped at three. The gun setup at **0FCA7** uses this rank and a second selector from the spawn command.

| Part | Selection |
| --- | --- |
| Base | 18E10 |
| Rank | Add 60 hex bytes per rank |
| Command bits 7–4 | Add six bytes per selector |
| Three words | First trigger, reset threshold, velocity table offset |

The first trigger and reset can both lead to shots. The first delay comes from a shifted random value masked by the first trigger minus one. A zero velocity pointer suppresses firing. In **0F8BF**, an active missile contact and a newly acquired target have different results. At **0F907** the CPU saves BP into the seeker and explicitly clears carry. Locking on does not count as a hit.

## More table walks

| Address | Detail |
| --- | --- |
| 10B5C | 34 name-entry tiles. The last two selections erase and finish. The seven destinations follow at 10B7E |
| 111B0 | Five ship speed tables, each with sixteen signed 8.8 velocity pairs indexed by the low four input bits |
| 12C94 | Four records for the heavy enemy's salvo. Each contains two velocities and two choices of direction |
| 186B4, 186CC | Two bonus-life schedules. 0ED8D compares the packed bytes strictly. The first threshold of 49,999 awards the life at 50,000 |
| 19250 | A formation has distinct selectors for position, path and firing pattern. The last also supplies the child count |
| 193C4 | Six panel descriptions lead to lists of relative tile edits. At 09154 the column changes without propagating carry to the row |
| 1945C | Eighteen ships in the ending formation each select a script, starting Y and palette. The update completes the current step even when it advances the pointer |

## Reading the addresses

Numbers in the discussion are hexadecimal unless explicitly marked decimal. The listing uses physical byte offsets, so entries remain searchable across segment boundaries. In the HTML, select an address for its incoming and outgoing references. Search by part of a symbol, such as carrier, or enter a physical address. Addresses inside an instruction or external data region select its starting row.

| Physical range | Interpretation |
| --- | --- |
| 00000–003FF | Interrupt vectors. Entries 20, 21 and 22 differ from the default |
| 00400–10055 | Main code at CS 0040. Subtract 0400 for a near IP |
| 10400–1FFFF | Switch tables, scores, movement, graphics and event records |
| 20000–2FFFF | The startup loop at 00426 copies the even lane into sound RAM |
| 30000–38FFF | 256 blocks of 144 bytes each in decimal. Each holds 8 × 6 cells |
| 39000–3963C | Diagnostics at CS 3900 |
| 39800–3AFFF | Three input recordings of 2,048 bytes each, for stages 4, 2 and 3 |
| 3B000–3F7FF | Sprite and tile colour source banks |
| 3F800–3FC39 | Power-on checks and setup at CS 3F00 |
| 3FFF0 | Reset jump, fetched through the mirror at FFFF0 |
| 3FFFE | Checksum adjustment word 4BF0 |

The work RAM segment is normally 4000. Add 40000 to an offset in ram.csv. When ES is 1000, ES:B92D means 1B92D. Segment registers change during copying and drawing. RAM annotations identify familiar offsets and depend on the active segment.

## Places worth exploring

| Start | What to follow |
| --- | --- |
| 3F858 | The board adds individual bytes, removes the last two contributions and adds those bytes back as a word. B410 + 4BF0 wraps to zero |
| 004D0 | A worker runs between interrupts and consumes jobs from an eight-byte ring. The code shows the scheduling mechanism. It cannot establish the designers’ intentions |
| 00576 | The demo consumes a recorded input byte and wraps the cursor with 07FF. At 005B9 the normal edge detector processes it |
| 0063B | The controller runs slot zero, then 40 fixed slots in decimal, then a priority list starting at 0540 |
| 007A6, 007EC | Object allocation and recycling. The dispatcher reads the successor after the callback. Recycling preserves this link |
| 01846, 01A60 | Ranking insertion and seven-character name entry |
| 01FCC, 0201B, 020A6 | Single, double and triple sprite submissions |
| 0226C, 022B5 | Terrain tests against one layer or both |
| 055EE, 0563E | Shared palette banks and reference counts |
| 07CF8, 134B6, 134E2 | A snake command selects a variant, path and lane. The two release schedules give callback IPs and delays for the individual links |
| 0C4EC, 16416 | Force contact with the core and the separate age-triggered callback list |
| 0ECBD | The score and stage subtotal each receive a seven-digit packed-decimal addition |
| 0EE51, 1C627, 1D68F | Five block references per map column. Bits 14 and 15 select horizontal and vertical reflection |
| 39323, 1EB07 | Service menu selection and the five near pointers relative to 39000 |

A linked object's word at BP+00 is its near callback IP. BP+04 and BP+08 hold X and Y in the common layout. BP+18 is the priority and BP+1A and BP+1C are the preceding and following links. The dispatcher ends on FFFF. Object-specific fields vary with the routine.

## Verification

Run `py check_indexes.py` from the extracted folder to check the event fields, reference destinations and movement totals against the listing. This check uses the Python standard library and needs no ROM. The separate assembly check below compares the machine bytes.

The original World parent ZIP is required only for verification or assembly. A merged ZIP works if the four World chips are at its root. The verifier reads only rt_r-l0-b.3b, rt_r-h0-b.1b, rt_r-l1-b.3c and rt_r-h1-b.1c. The low chip supplies even bytes and the high chip supplies odd bytes in each pair.

From a Windows command prompt with Python installed, check the supplied image with

    py verify.py rtype.zip

For a complete comparison use an x86 GNU binutils installation with as and objcopy on the path. Tested under Linux with GNU binutils 2.44. Under WSL, run the following from the extracted folder.

    python3 verify.py rtype.zip --assemble

The verifier checks SHA-256, assembles in a temporary directory and compares every byte. It leaves the original archive untouched. The assembled image matched all 262,144 bytes, CRC32 89202CFB. Of these, 161,111 bytes come from 29 external data ranges via .incbin. The comparison verifies layout and encoding. It cannot establish the meaning of every instruction.

The NEC instruction ADD4S is encoded as 0F 20. A modern x86 decoder can swallow the following byte as a control-register operand. The macro preserves the two-byte instruction at 05521, 05542, 05562, 05580, 0ECEF and 0ED09. JMP16 preserves the original near jump when a short jump would also fit. Explicit byte and word directives retain alternative encodings where GNU as otherwise chooses different bytes. The decoded instruction appears alongside them. The {load} prefix selects an encoding direction in GNU as.

## Evidence and limits

The listing contains 23,280 instruction starts across 67,282 bytes. Of these, 13,118 starts were observed during sampled runs, 8,563 more were identified through static control flow or known entry points and 1,599 were decoded linearly between identified blocks. Linear regions deserve the most scrutiny. A byte match alone cannot exclude embedded data.

All 2,601 direct calls resolve to 209 named destinations. The 856 descriptive labels include internal states and entry points. They are reconstructed names. The 2,332 generic loc labels include branch targets, internal positions and unresolved code. Routine names describe observed operations or inferred roles, not original developer symbols. The reference index includes direct transfers, selected callback assignments, vectors and decoded tables. Computed destinations may have additional callers. Event and script references originate at the record start. The sound CPU program and external data regions are outside the V30 instruction listing.

| File | Contents |
| --- | --- |
| symbols.csv | Physical address, CS and IP, symbol, reference count and evidence at that address |
| references.csv | 9,904 references including inferred table dispatches |
| ram.csv | 119 named offsets and their physical addresses |
| events.csv | 787 scroll records with binary fields. Import as text to preserve leading zeros |
| movement.csv | Segment lengths, displacement in game coordinates, directory reference counts and decoded steps |
| regions.csv | Inclusive ranges imported from the original program. Names identify the start and may cover additional tables |

The original game and program belong to their respective rights holders. This study includes no ROM archive or standalone program image.
