# Assembly Simulator

A visual, interactive tool for learning assembly language. Watch data flow through registers and memory in real-time as you step through instructions.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Features

- **Multi-Architecture Support** - Learn MIPS, x86, x86-64, and ARM assembly
- **Visual CPU Simulation** - See registers and memory update in real-time with highlighting
- **Step-by-Step Execution** - Run one instruction at a time with detailed explanations
- **Data Flow Visualization** - Understand exactly where data moves (register to register, memory to register, etc.)
- **Syntax Highlighting** - Color-coded instructions, registers, comments, and numbers
- **Built-in Examples** - Pre-loaded programs for each architecture to get you started
- **Save Your Own Programs** - Create and save custom programs for practice
- **Glossary Panel** - 50+ assembly terms explained with searchable interface
- **Dark Theme** - Professional dark UI that's easy on the eyes

## Installation

### Requirements

- Python 3.8 or higher
- Tkinter (usually included with Python)

### Clone and Run

```bash
git clone https://github.com/lalomorales22/assembly-simulator.git
cd assembly-simulator
python3 assembly_simulator.py
```

## Usage

### Basic Controls

| Button | Action |
|--------|--------|
| **STEP** | Execute one instruction and see the explanation |
| **RUN ALL** | Animate through all instructions automatically |
| **RESET** | Reset CPU state and start over |
| **SAVE** | Save your current code as a custom program |
| **DELETE** | Delete a custom program |

### Writing Code

1. Select an architecture from the dropdown (MIPS, x86, x86-64, ARM)
2. Write assembly code in the editor or load an example
3. Click **STEP** to execute one line at a time
4. Watch the registers light up as values change
5. Read the explanation panel to understand what happened

### Number Formats

The simulator supports multiple number formats:

```asm
li $t0, 42        # Decimal
li $t1, 0xFF      # Hexadecimal
li $t2, 0b1010    # Binary
```

### Saving Custom Programs

1. Write your assembly code in the editor
2. Click **SAVE**
3. Enter a name for your program
4. Your program appears under "MY PROGRAMS" in the dropdown
5. Programs persist between sessions (saved to `my_programs.json`)

## Supported Architectures

### MIPS
Classic RISC architecture commonly used in education. Registers: `$zero`, `$t0-$t9`, `$s0-$s7`, `$a0-$a3`, `$v0-$v1`, `$sp`, `$ra`, etc.

```asm
li $t0, 10       # Load immediate
li $t1, 20
add $t2, $t0, $t1  # $t2 = 30
```

### x86 (32-bit)
Classic Intel/AMD architecture. Registers: `EAX`, `EBX`, `ECX`, `EDX`, `ESP`, `EBP`, etc.

```asm
mov eax, 10
mov ebx, 20
add eax, ebx     ; EAX = 30
```

### x86-64 (64-bit)
Modern 64-bit extension. Registers: `RAX`, `RBX`, `RCX`, `RDX`, `R8-R15`, `RSP`, `RBP`, etc.

```asm
mov rax, 10
mov rbx, 20
add rax, rbx     ; RAX = 30
```

### ARM
Energy-efficient RISC architecture. Registers: `R0-R12`, `SP`, `LR`, `PC`.

```asm
mov r0, #10
mov r1, #20
add r2, r0, r1   ; R2 = 30
```

## Supported Instructions

### MIPS
`add`, `addi`, `sub`, `mul`, `div`, `and`, `or`, `xor`, `sll`, `srl`, `li`, `la`, `move`, `lw`, `sw`, `slt`, `slti`, `beq`, `bne`, `j`, `jal`, `jr`, `syscall`

### x86/x86-64
`mov`, `add`, `sub`, `mul`, `imul`, `xor`, `push`, `pop`, `lea`, `cmp`, `inc`, `dec`, `jmp`, `je`, `jne`, `call`, `ret`, `nop`

### ARM
`mov`, `add`, `sub`, `mul`, `ldr`, `str`, `cmp`, `b`, `beq`, `bne`, `bl`, `bx`

## Glossary Highlights

The built-in glossary explains key concepts:

- **Register** - Fast storage inside the CPU
- **Memory** - RAM accessed by address
- **Stack** - LIFO data structure for function calls
- **ALU** - Arithmetic Logic Unit
- **RISC vs CISC** - Architecture philosophies
- And 45+ more terms...

## Screenshots

*Add your own screenshots here*

```
┌─────────────────────────────────────────────────────────────┐
│  CODE EDITOR     │  REGISTERS        │  GLOSSARY           │
│                  │  ┌──────────────┐ │                     │
│  li $t0, 10      │  │ $t0: 10     │ │  Register:          │
│  li $t1, 20      │  │ $t1: 20     │ │  A small, fast      │
│  add $t2,$t0,$t1 │  │ $t2: 30  ◄──┤ │  storage location...│
│                  │  └──────────────┘ │                     │
│  [STEP] [RUN]    │  MEMORY           │  Memory:            │
│                  │  [0]: 0  [4]: 0   │  The computer's     │
│  EXPLANATION     │  [8]: 0  [12]: 0  │  RAM...             │
│  ADD: Added $t0  │                   │                     │
│  and $t1...      │  DATA FLOW        │                     │
│                  │  $t0 + $t1 -> $t2 │                     │
└─────────────────────────────────────────────────────────────┘
```

## File Structure

```
assembly-simulator/
├── assembly_simulator.py   # Main application
├── my_programs.json        # Your saved custom programs (auto-created)
└── README.md
```

## Contributing

Contributions are welcome! Feel free to:

- Add support for more instructions
- Improve explanations
- Add more example programs
- Fix bugs

## License

MIT License - feel free to use this for learning and teaching.

## Author

**Lalo Morales**
GitHub: [@lalomorales22](https://github.com/lalomorales22)

---

*Built for learning assembly language the visual way.*
