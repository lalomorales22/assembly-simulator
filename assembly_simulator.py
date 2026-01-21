#!/usr/bin/env python3
"""
Assembly Language Learning Simulator
A visual, interactive tool for learning assembly language concepts
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
import re
import time
import json
import os
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from enum import Enum
import threading

# ============================================================================
# THEME CONFIGURATION - Professional Dark Theme
# ============================================================================

COLORS = {
    'bg_dark': '#1a1a2e',
    'bg_medium': '#16213e',
    'bg_light': '#0f3460',
    'accent': '#e94560',
    'accent_hover': '#ff6b6b',
    'text': '#eaeaea',
    'text_dim': '#a0a0a0',
    'text_bright': '#ffffff',
    'success': '#4ecca3',
    'warning': '#ffc107',
    'error': '#ff6b6b',
    'register': '#00d9ff',
    'memory': '#b088f9',
    'instruction': '#ffd93d',
    'data_flow': '#4ecca3',
    'highlight': '#e94560',
}

FONTS = {
    'title': ('Consolas', 18, 'bold'),
    'heading': ('Consolas', 14, 'bold'),
    'subheading': ('Consolas', 12, 'bold'),
    'code': ('Consolas', 11),
    'small': ('Consolas', 10),
    'tiny': ('Consolas', 9),
}


# ============================================================================
# CPU SIMULATOR - Multi-Architecture Support
# ============================================================================

class Architecture(Enum):
    MIPS = "MIPS"
    X86 = "x86"
    X86_64 = "x86-64"
    ARM = "ARM"


@dataclass
class CPUState:
    """Represents the complete state of a simulated CPU"""
    registers: Dict[str, int] = field(default_factory=dict)
    memory: Dict[int, int] = field(default_factory=dict)
    pc: int = 0  # Program Counter
    flags: Dict[str, bool] = field(default_factory=dict)
    architecture: Architecture = Architecture.MIPS


class AssemblySimulator:
    """Multi-architecture assembly simulator"""

    ARCHITECTURES = {
        Architecture.MIPS: {
            'registers': ['$zero', '$at', '$v0', '$v1', '$a0', '$a1', '$a2', '$a3',
                         '$t0', '$t1', '$t2', '$t3', '$t4', '$t5', '$t6', '$t7',
                         '$s0', '$s1', '$s2', '$s3', '$s4', '$s5', '$s6', '$s7',
                         '$t8', '$t9', '$k0', '$k1', '$gp', '$sp', '$fp', '$ra'],
            'word_size': 32,
            'description': 'MIPS - Used in education, embedded systems, game consoles'
        },
        Architecture.X86: {
            'registers': ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP',
                         'EIP', 'EFLAGS'],
            'word_size': 32,
            'description': 'x86 - Classic Intel/AMD 32-bit architecture'
        },
        Architecture.X86_64: {
            'registers': ['RAX', 'RBX', 'RCX', 'RDX', 'RSI', 'RDI', 'RSP', 'RBP',
                         'R8', 'R9', 'R10', 'R11', 'R12', 'R13', 'R14', 'R15',
                         'RIP', 'RFLAGS'],
            'word_size': 64,
            'description': 'x86-64 - Modern 64-bit Intel/AMD architecture'
        },
        Architecture.ARM: {
            'registers': ['R0', 'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7',
                         'R8', 'R9', 'R10', 'R11', 'R12', 'SP', 'LR', 'PC', 'CPSR'],
            'word_size': 32,
            'description': 'ARM - Mobile devices, Raspberry Pi, Apple Silicon'
        }
    }

    def __init__(self, architecture: Architecture = Architecture.MIPS):
        self.architecture = architecture
        self.state = CPUState(architecture=architecture)
        self.reset()
        self.execution_history: List[str] = []
        self.last_modified_register: Optional[str] = None
        self.last_modified_memory: Optional[int] = None
        self.last_explanation: str = ""

    def reset(self):
        """Reset CPU to initial state"""
        arch_info = self.ARCHITECTURES[self.architecture]
        self.state.registers = {reg: 0 for reg in arch_info['registers']}
        self.state.memory = {i: 0 for i in range(0, 256, 4)}  # 256 bytes of memory
        self.state.pc = 0
        self.state.flags = {'zero': False, 'negative': False, 'carry': False, 'overflow': False}
        self.execution_history = []
        self.last_modified_register = None
        self.last_modified_memory = None

        # Set stack pointer for architectures that use it
        if self.architecture == Architecture.MIPS:
            self.state.registers['$sp'] = 252
        elif self.architecture == Architecture.X86:
            self.state.registers['ESP'] = 252
        elif self.architecture == Architecture.X86_64:
            self.state.registers['RSP'] = 252
        elif self.architecture == Architecture.ARM:
            self.state.registers['SP'] = 252

    def set_architecture(self, architecture: Architecture):
        """Switch to a different architecture"""
        self.architecture = architecture
        self.state.architecture = architecture
        self.reset()

    def parse_value(self, value_str: str) -> int:
        """Parse a numeric value (decimal, hex, or binary)"""
        value_str = value_str.strip()
        if value_str.startswith('0x') or value_str.startswith('0X'):
            return int(value_str, 16)
        elif value_str.startswith('0b') or value_str.startswith('0B'):
            return int(value_str, 2)
        elif value_str.startswith('#'):
            # Handle #0b for binary with ARM-style prefix
            inner = value_str[1:]
            if inner.startswith('0b') or inner.startswith('0B'):
                return int(inner, 2)
            elif inner.startswith('0x') or inner.startswith('0X'):
                return int(inner, 16)
            return int(inner)
        else:
            return int(value_str)

    def get_register_value(self, reg: str) -> int:
        """Get value from a register"""
        reg = reg.strip()
        if reg in self.state.registers:
            return self.state.registers[reg]
        raise ValueError(f"Unknown register: {reg}")

    def set_register_value(self, reg: str, value: int):
        """Set value in a register"""
        reg = reg.strip()
        if reg in self.state.registers:
            # $zero register in MIPS is always 0
            if self.architecture == Architecture.MIPS and reg == '$zero':
                return
            self.state.registers[reg] = value
            self.last_modified_register = reg
        else:
            raise ValueError(f"Unknown register: {reg}")

    def execute_instruction(self, instruction: str) -> Tuple[bool, str]:
        """
        Execute a single instruction and return (success, explanation)
        """
        instruction = instruction.strip()
        if not instruction or instruction.startswith('#') or instruction.startswith(';'):
            return True, "Comment or empty line - skipped"

        # Remove comments
        if '#' in instruction:
            instruction = instruction[:instruction.index('#')].strip()
        if ';' in instruction:
            instruction = instruction[:instruction.index(';')].strip()

        if not instruction:
            return True, "Empty line after removing comments"

        # Skip labels
        if instruction.endswith(':'):
            return True, f"Label '{instruction[:-1]}' - marks a location in code for jumps"

        parts = instruction.replace(',', ' ').split()
        if not parts:
            return True, "Empty instruction"

        op = parts[0].upper()
        args = parts[1:] if len(parts) > 1 else []

        try:
            if self.architecture == Architecture.MIPS:
                return self._execute_mips(op, args, instruction)
            elif self.architecture in [Architecture.X86, Architecture.X86_64]:
                return self._execute_x86(op, args, instruction)
            elif self.architecture == Architecture.ARM:
                return self._execute_arm(op, args, instruction)
        except Exception as e:
            return False, f"Error: {str(e)}"

        return False, f"Unknown instruction: {op}"

    def _execute_mips(self, op: str, args: List[str], full_instruction: str) -> Tuple[bool, str]:
        """Execute MIPS instructions"""

        # Arithmetic instructions
        if op == 'ADD':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 + val2
                self.set_register_value(rd, result)
                return True, (f"ADD: Added values from {rs} ({val1}) and {rt} ({val2})\n"
                            f"Result {result} stored in {rd}\n"
                            f"DATA FLOW: {rs} + {rt} -> {rd}")

        elif op == 'ADDI':
            if len(args) >= 3:
                rt, rs, imm = args[0], args[1], args[2]
                val = self.get_register_value(rs)
                immediate = self.parse_value(imm)
                result = val + immediate
                self.set_register_value(rt, result)
                return True, (f"ADDI: Add Immediate - adds a constant to a register\n"
                            f"Took value {val} from {rs}, added immediate value {immediate}\n"
                            f"Result {result} stored in {rt}\n"
                            f"DATA FLOW: {rs} + {immediate} -> {rt}")

        elif op == 'SUB':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 - val2
                self.set_register_value(rd, result)
                return True, (f"SUB: Subtracted {rt} ({val2}) from {rs} ({val1})\n"
                            f"Result {result} stored in {rd}\n"
                            f"DATA FLOW: {rs} - {rt} -> {rd}")

        elif op == 'MUL' or op == 'MULT':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 * val2
                self.set_register_value(rd, result)
                return True, (f"MUL: Multiplied {rs} ({val1}) by {rt} ({val2})\n"
                            f"Result {result} stored in {rd}\n"
                            f"DATA FLOW: {rs} * {rt} -> {rd}")

        elif op == 'DIV':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                if val2 == 0:
                    return False, "Division by zero error!"
                result = val1 // val2
                self.set_register_value(rd, result)
                return True, (f"DIV: Divided {rs} ({val1}) by {rt} ({val2})\n"
                            f"Result {result} stored in {rd}\n"
                            f"DATA FLOW: {rs} / {rt} -> {rd}")

        # Logical instructions
        elif op == 'AND':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 & val2
                self.set_register_value(rd, result)
                return True, (f"AND: Bitwise AND operation\n"
                            f"Each bit is 1 only if BOTH input bits are 1\n"
                            f"{rs}={val1:08b} AND {rt}={val2:08b} = {result:08b}\n"
                            f"DATA FLOW: {rs} & {rt} -> {rd}")

        elif op == 'OR':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 | val2
                self.set_register_value(rd, result)
                return True, (f"OR: Bitwise OR operation\n"
                            f"Each bit is 1 if EITHER input bit is 1\n"
                            f"{rs}={val1:08b} OR {rt}={val2:08b} = {result:08b}\n"
                            f"DATA FLOW: {rs} | {rt} -> {rd}")

        elif op == 'XOR':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = val1 ^ val2
                self.set_register_value(rd, result)
                return True, (f"XOR: Bitwise XOR (exclusive or)\n"
                            f"Each bit is 1 if inputs are DIFFERENT\n"
                            f"{rs}={val1:08b} XOR {rt}={val2:08b} = {result:08b}\n"
                            f"DATA FLOW: {rs} ^ {rt} -> {rd}")

        elif op == 'SLL':
            if len(args) >= 3:
                rd, rt, shamt = args[0], args[1], args[2]
                val = self.get_register_value(rt)
                shift = self.parse_value(shamt)
                result = (val << shift) & 0xFFFFFFFF
                self.set_register_value(rd, result)
                return True, (f"SLL: Shift Left Logical by {shift} bits\n"
                            f"Multiplies by 2^{shift} = {2**shift}\n"
                            f"{val} << {shift} = {result}\n"
                            f"DATA FLOW: {rt} << {shift} -> {rd}")

        elif op == 'SRL':
            if len(args) >= 3:
                rd, rt, shamt = args[0], args[1], args[2]
                val = self.get_register_value(rt)
                shift = self.parse_value(shamt)
                result = val >> shift
                self.set_register_value(rd, result)
                return True, (f"SRL: Shift Right Logical by {shift} bits\n"
                            f"Divides by 2^{shift} = {2**shift}\n"
                            f"{val} >> {shift} = {result}\n"
                            f"DATA FLOW: {rt} >> {shift} -> {rd}")

        # Data movement
        elif op == 'LI':
            if len(args) >= 2:
                rt, imm = args[0], args[1]
                value = self.parse_value(imm)
                self.set_register_value(rt, value)
                return True, (f"LI: Load Immediate - loads a constant directly into register\n"
                            f"Value {value} (0x{value:X}) loaded into {rt}\n"
                            f"DATA FLOW: {value} -> {rt}")

        elif op == 'LA':
            if len(args) >= 2:
                rt, addr = args[0], args[1]
                try:
                    address = self.parse_value(addr)
                except:
                    address = hash(addr) % 256  # Symbolic address
                self.set_register_value(rt, address)
                return True, (f"LA: Load Address - loads a memory address into register\n"
                            f"Address {address} loaded into {rt}\n"
                            f"DATA FLOW: &{addr} -> {rt}")

        elif op == 'MOVE':
            if len(args) >= 2:
                rd, rs = args[0], args[1]
                val = self.get_register_value(rs)
                self.set_register_value(rd, val)
                return True, (f"MOVE: Copy value from one register to another\n"
                            f"Value {val} copied from {rs} to {rd}\n"
                            f"DATA FLOW: {rs} -> {rd}")

        # Memory operations
        elif op == 'LW':
            if len(args) >= 2:
                rt = args[0]
                # Parse offset(base) format
                mem_ref = args[1]
                match = re.match(r'(-?\d+)?\((\$\w+)\)', mem_ref)
                if match:
                    offset = int(match.group(1)) if match.group(1) else 0
                    base = match.group(2)
                    base_addr = self.get_register_value(base)
                    addr = base_addr + offset
                else:
                    addr = self.parse_value(mem_ref)
                    offset = 0
                    base = "direct"

                addr = addr % 256  # Wrap to memory size
                value = self.state.memory.get(addr, 0)
                self.set_register_value(rt, value)
                return True, (f"LW: Load Word from memory into register\n"
                            f"Address calculated: base({base_addr if match else addr}) + offset({offset}) = {addr}\n"
                            f"Value {value} at memory[{addr}] loaded into {rt}\n"
                            f"DATA FLOW: Memory[{addr}] -> {rt}")

        elif op == 'SW':
            if len(args) >= 2:
                rt = args[0]
                mem_ref = args[1]
                match = re.match(r'(-?\d+)?\((\$\w+)\)', mem_ref)
                if match:
                    offset = int(match.group(1)) if match.group(1) else 0
                    base = match.group(2)
                    base_addr = self.get_register_value(base)
                    addr = base_addr + offset
                else:
                    addr = self.parse_value(mem_ref)
                    offset = 0

                addr = addr % 256
                value = self.get_register_value(rt)
                self.state.memory[addr] = value
                self.last_modified_memory = addr
                return True, (f"SW: Store Word from register into memory\n"
                            f"Address: {addr}, Value from {rt}: {value}\n"
                            f"DATA FLOW: {rt} -> Memory[{addr}]")

        # Comparison
        elif op == 'SLT':
            if len(args) >= 3:
                rd, rs, rt = args[0], args[1], args[2]
                val1 = self.get_register_value(rs)
                val2 = self.get_register_value(rt)
                result = 1 if val1 < val2 else 0
                self.set_register_value(rd, result)
                return True, (f"SLT: Set on Less Than - comparison instruction\n"
                            f"If {rs}({val1}) < {rt}({val2}), set {rd} to 1, else 0\n"
                            f"Result: {result} ({'true' if result else 'false'})\n"
                            f"DATA FLOW: ({rs} < {rt}) -> {rd}")

        elif op == 'SLTI':
            if len(args) >= 3:
                rt, rs, imm = args[0], args[1], args[2]
                val = self.get_register_value(rs)
                immediate = self.parse_value(imm)
                result = 1 if val < immediate else 0
                self.set_register_value(rt, result)
                return True, (f"SLTI: Set on Less Than Immediate\n"
                            f"If {rs}({val}) < {immediate}, set {rt} to 1, else 0\n"
                            f"Result: {result}\n"
                            f"DATA FLOW: ({rs} < {immediate}) -> {rt}")

        # Branch/Jump (simplified - no actual jumping in this simulator)
        elif op in ['BEQ', 'BNE', 'J', 'JAL', 'JR']:
            return True, (f"{op}: Branch/Jump instruction\n"
                         f"In a real CPU, this would change the program counter\n"
                         f"Used for loops, conditionals, and function calls")

        # System calls
        elif op == 'SYSCALL':
            return True, ("SYSCALL: System Call - requests OS services\n"
                         f"$v0 contains the syscall number: {self.state.registers.get('$v0', 0)}\n"
                         "Common syscalls: 1=print int, 4=print string, 10=exit")

        return False, f"Unknown MIPS instruction: {op}"

    def _execute_x86(self, op: str, args: List[str], full_instruction: str) -> Tuple[bool, str]:
        """Execute x86/x86-64 instructions"""

        # Determine if 64-bit
        is_64 = self.architecture == Architecture.X86_64

        if op == 'MOV':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                if src in self.state.registers:
                    value = self.get_register_value(src)
                else:
                    value = self.parse_value(src)
                self.set_register_value(dest, value)
                return True, (f"MOV: Move data from source to destination\n"
                            f"Value {value} moved to {dest}\n"
                            f"DATA FLOW: {src} -> {dest}")

        elif op == 'ADD':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(dest)
                if src in self.state.registers:
                    val2 = self.get_register_value(src)
                else:
                    val2 = self.parse_value(src)
                result = val1 + val2
                self.set_register_value(dest, result)
                return True, (f"ADD: Add source to destination\n"
                            f"{dest}({val1}) + {src}({val2}) = {result}\n"
                            f"DATA FLOW: {dest} + {src} -> {dest}")

        elif op == 'SUB':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(dest)
                if src in self.state.registers:
                    val2 = self.get_register_value(src)
                else:
                    val2 = self.parse_value(src)
                result = val1 - val2
                self.set_register_value(dest, result)
                return True, (f"SUB: Subtract source from destination\n"
                            f"{dest}({val1}) - {src}({val2}) = {result}\n"
                            f"DATA FLOW: {dest} - {src} -> {dest}")

        elif op == 'MUL' or op == 'IMUL':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(dest)
                if src in self.state.registers:
                    val2 = self.get_register_value(src)
                else:
                    val2 = self.parse_value(src)
                result = val1 * val2
                self.set_register_value(dest, result)
                return True, (f"{'IMUL' if op == 'IMUL' else 'MUL'}: Multiply\n"
                            f"{dest}({val1}) * {src}({val2}) = {result}\n"
                            f"DATA FLOW: {dest} * {src} -> {dest}")

        elif op == 'XOR':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(dest)
                if src in self.state.registers:
                    val2 = self.get_register_value(src)
                else:
                    val2 = self.parse_value(src)
                result = val1 ^ val2
                self.set_register_value(dest, result)
                if dest == src:
                    return True, (f"XOR {dest}, {dest}: Common idiom to set register to ZERO\n"
                                f"Any value XOR itself = 0\n"
                                f"DATA FLOW: 0 -> {dest}")
                return True, (f"XOR: Bitwise exclusive OR\n"
                            f"{val1:08b} XOR {val2:08b} = {result:08b}\n"
                            f"DATA FLOW: {dest} ^ {src} -> {dest}")

        elif op == 'PUSH':
            if len(args) >= 1:
                src = args[0].upper()
                sp_reg = 'RSP' if is_64 else 'ESP'
                sp = self.get_register_value(sp_reg)
                val = self.get_register_value(src)
                sp -= 4
                self.state.memory[sp % 256] = val
                self.set_register_value(sp_reg, sp)
                self.last_modified_memory = sp % 256
                return True, (f"PUSH: Push value onto the stack\n"
                            f"1. Decremented {sp_reg} by 4 (stack grows DOWN)\n"
                            f"2. Stored {src}({val}) at memory[{sp % 256}]\n"
                            f"DATA FLOW: {src} -> Stack[{sp % 256}]")

        elif op == 'POP':
            if len(args) >= 1:
                dest = args[0].upper()
                sp_reg = 'RSP' if is_64 else 'ESP'
                sp = self.get_register_value(sp_reg)
                val = self.state.memory.get(sp % 256, 0)
                self.set_register_value(dest, val)
                self.set_register_value(sp_reg, sp + 4)
                return True, (f"POP: Pop value from stack into register\n"
                            f"1. Loaded value {val} from memory[{sp % 256}]\n"
                            f"2. Incremented {sp_reg} by 4\n"
                            f"DATA FLOW: Stack[{sp % 256}] -> {dest}")

        elif op == 'LEA':
            if len(args) >= 2:
                dest = args[0].upper()
                # Simplified - just load the address value
                self.set_register_value(dest, 100)  # Example address
                return True, (f"LEA: Load Effective Address\n"
                            f"Calculates address WITHOUT accessing memory\n"
                            f"Often used for pointer arithmetic and optimization\n"
                            f"DATA FLOW: address -> {dest}")

        elif op == 'CMP':
            if len(args) >= 2:
                op1, op2 = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(op1)
                if op2 in self.state.registers:
                    val2 = self.get_register_value(op2)
                else:
                    val2 = self.parse_value(op2)
                diff = val1 - val2
                self.state.flags['zero'] = (diff == 0)
                self.state.flags['negative'] = (diff < 0)
                return True, (f"CMP: Compare two values (sets flags, no result stored)\n"
                            f"Computed {op1}({val1}) - {op2}({val2}) = {diff}\n"
                            f"Zero flag: {self.state.flags['zero']} (equal?)\n"
                            f"Negative flag: {self.state.flags['negative']} (less than?)")

        elif op == 'INC':
            if len(args) >= 1:
                dest = args[0].upper()
                val = self.get_register_value(dest)
                self.set_register_value(dest, val + 1)
                return True, (f"INC: Increment by 1\n"
                            f"{dest}: {val} -> {val + 1}\n"
                            f"DATA FLOW: {dest} + 1 -> {dest}")

        elif op == 'DEC':
            if len(args) >= 1:
                dest = args[0].upper()
                val = self.get_register_value(dest)
                self.set_register_value(dest, val - 1)
                return True, (f"DEC: Decrement by 1\n"
                            f"{dest}: {val} -> {val - 1}\n"
                            f"DATA FLOW: {dest} - 1 -> {dest}")

        elif op in ['JMP', 'JE', 'JNE', 'JG', 'JL', 'JGE', 'JLE', 'CALL', 'RET']:
            return True, (f"{op}: Control flow instruction\n"
                         f"Changes program execution path\n"
                         f"Used for loops, conditions, function calls")

        elif op == 'NOP':
            return True, "NOP: No Operation - does nothing (used for alignment/timing)"

        return False, f"Unknown x86 instruction: {op}"

    def _execute_arm(self, op: str, args: List[str], full_instruction: str) -> Tuple[bool, str]:
        """Execute ARM instructions"""

        if op == 'MOV':
            if len(args) >= 2:
                dest, src = args[0].upper(), args[1].upper()
                if src.startswith('#'):
                    value = self.parse_value(src)
                elif src in self.state.registers:
                    value = self.get_register_value(src)
                else:
                    value = self.parse_value(src)
                self.set_register_value(dest, value)
                return True, (f"MOV: Move value to register\n"
                            f"Value {value} stored in {dest}\n"
                            f"DATA FLOW: {src} -> {dest}")

        elif op == 'ADD':
            if len(args) >= 3:
                rd, rn, op2 = args[0].upper(), args[1].upper(), args[2].upper()
                val1 = self.get_register_value(rn)
                if op2.startswith('#'):
                    val2 = self.parse_value(op2)
                elif op2 in self.state.registers:
                    val2 = self.get_register_value(op2)
                else:
                    val2 = self.parse_value(op2)
                result = val1 + val2
                self.set_register_value(rd, result)
                return True, (f"ADD: Add two values\n"
                            f"{rn}({val1}) + {op2}({val2}) = {result}\n"
                            f"DATA FLOW: {rn} + {op2} -> {rd}")

        elif op == 'SUB':
            if len(args) >= 3:
                rd, rn, op2 = args[0].upper(), args[1].upper(), args[2].upper()
                val1 = self.get_register_value(rn)
                if op2.startswith('#'):
                    val2 = self.parse_value(op2)
                elif op2 in self.state.registers:
                    val2 = self.get_register_value(op2)
                else:
                    val2 = self.parse_value(op2)
                result = val1 - val2
                self.set_register_value(rd, result)
                return True, (f"SUB: Subtract\n"
                            f"{rn}({val1}) - {op2}({val2}) = {result}\n"
                            f"DATA FLOW: {rn} - {op2} -> {rd}")

        elif op == 'MUL':
            if len(args) >= 3:
                rd, rn, rm = args[0].upper(), args[1].upper(), args[2].upper()
                val1 = self.get_register_value(rn)
                val2 = self.get_register_value(rm)
                result = val1 * val2
                self.set_register_value(rd, result)
                return True, (f"MUL: Multiply\n"
                            f"{rn}({val1}) * {rm}({val2}) = {result}\n"
                            f"DATA FLOW: {rn} * {rm} -> {rd}")

        elif op == 'LDR':
            if len(args) >= 2:
                rt = args[0].upper()
                if args[1].startswith('='):
                    # Load literal
                    value = self.parse_value(args[1][1:])
                    self.set_register_value(rt, value)
                    return True, (f"LDR: Load literal value\n"
                                f"Value {value} loaded into {rt}\n"
                                f"DATA FLOW: {value} -> {rt}")
                else:
                    # Memory load
                    addr = 0
                    self.set_register_value(rt, self.state.memory.get(addr, 0))
                    return True, (f"LDR: Load from memory\n"
                                f"Value from memory loaded into {rt}\n"
                                f"DATA FLOW: Memory -> {rt}")

        elif op == 'STR':
            if len(args) >= 2:
                rt = args[0].upper()
                val = self.get_register_value(rt)
                addr = 0  # Simplified
                self.state.memory[addr] = val
                self.last_modified_memory = addr
                return True, (f"STR: Store to memory\n"
                            f"Value {val} from {rt} stored to memory\n"
                            f"DATA FLOW: {rt} -> Memory")

        elif op == 'CMP':
            if len(args) >= 2:
                rn, op2 = args[0].upper(), args[1].upper()
                val1 = self.get_register_value(rn)
                if op2.startswith('#'):
                    val2 = self.parse_value(op2)
                else:
                    val2 = self.get_register_value(op2)
                diff = val1 - val2
                self.state.flags['zero'] = (diff == 0)
                self.state.flags['negative'] = (diff < 0)
                return True, (f"CMP: Compare (sets condition flags)\n"
                            f"{rn}({val1}) - {op2}({val2}) = {diff}\n"
                            f"Flags updated for conditional instructions")

        elif op in ['B', 'BEQ', 'BNE', 'BGT', 'BLT', 'BL', 'BX']:
            return True, (f"{op}: Branch instruction\n"
                         f"Changes program flow based on conditions\n"
                         f"B=always, BEQ=if equal, BNE=if not equal, BL=call function")

        return False, f"Unknown ARM instruction: {op}"


# ============================================================================
# GLOSSARY - Assembly Language Terminology
# ============================================================================

GLOSSARY = {
    # Basic Concepts
    "Register": "A small, fast storage location inside the CPU. Think of it as a variable that the CPU can access instantly. Registers hold data being actively worked on.",

    "Memory": "The computer's RAM - a large storage area accessed by address. Slower than registers but much larger. Data must be loaded into registers to be processed.",

    "Instruction": "A single command the CPU executes. Each instruction performs one simple operation like adding two numbers or moving data.",

    "Opcode": "The part of an instruction that specifies WHAT operation to perform (ADD, SUB, MOV, etc.).",

    "Operand": "The data an instruction operates on. Can be registers, memory locations, or immediate values.",

    "Immediate": "A constant value written directly in the instruction. For example, 'ADD R1, R1, #5' - the 5 is an immediate value.",

    # Memory Concepts
    "Address": "A number identifying a specific location in memory. Like a house number on a street.",

    "Word": "The natural unit of data for a processor. On 32-bit systems, a word is 4 bytes (32 bits).",

    "Byte": "8 bits of data. The smallest addressable unit of memory.",

    "Stack": "A region of memory that grows and shrinks. Used for function calls, local variables, and saving registers. Works like a stack of plates - Last In, First Out (LIFO).",

    "Heap": "A region of memory for dynamic allocation. Data here persists until explicitly freed.",

    "Stack Pointer (SP)": "A register that points to the top of the stack. Updated automatically by PUSH/POP operations.",

    "Program Counter (PC)": "A register holding the address of the NEXT instruction to execute. Also called Instruction Pointer (IP).",

    # Data Movement
    "Load": "Copy data FROM memory INTO a register. The memory is unchanged.",

    "Store": "Copy data FROM a register INTO memory. The register is unchanged.",

    "Move (MOV)": "Copy data from one place to another. Despite the name, it copies - the source is unchanged.",

    "Push": "Add data to the top of the stack. Decrements stack pointer, then stores value.",

    "Pop": "Remove data from the top of the stack. Loads value, then increments stack pointer.",

    # Arithmetic & Logic
    "ALU": "Arithmetic Logic Unit - the part of the CPU that performs math and logic operations.",

    "Bitwise": "Operations performed on individual bits. AND, OR, XOR, NOT operate bit-by-bit.",

    "Shift": "Move all bits left or right. Left shift multiplies by 2, right shift divides by 2.",

    "Overflow": "When a calculation produces a result too large to fit in the destination.",

    "Carry": "When an addition produces a bit that doesn't fit, it's 'carried' to the next column.",

    # Control Flow
    "Branch": "Jump to a different instruction based on a condition. Used for if-statements and loops.",

    "Jump": "Unconditionally go to a different instruction address.",

    "Call": "Jump to a function/subroutine, saving the return address so we can come back.",

    "Return": "Jump back to where a function was called from.",

    "Flag": "A single bit indicating a condition (zero result, negative, overflow, etc.). Set by operations, tested by branches.",

    # Architectures
    "MIPS": "A RISC architecture designed for clarity and education. Uses $-prefixed register names. Common in university courses.",

    "x86": "Intel's CISC architecture. Complex but ubiquitous. Used in most PCs.",

    "x86-64": "64-bit extension of x86. Also called AMD64. Used in modern PCs.",

    "ARM": "Energy-efficient RISC architecture. Used in phones, tablets, Raspberry Pi, and Apple Silicon Macs.",

    "RISC": "Reduced Instruction Set Computer. Simple instructions, more registers, easy to learn. (MIPS, ARM)",

    "CISC": "Complex Instruction Set Computer. Powerful instructions, fewer registers. (x86)",

    # MIPS Specific
    "$zero": "MIPS register that always contains 0. Writes to it are ignored.",
    "$v0-$v1": "MIPS return value registers. Functions put their results here.",
    "$a0-$a3": "MIPS argument registers. Pass first 4 function arguments here.",
    "$t0-$t9": "MIPS temporary registers. Not preserved across function calls.",
    "$s0-$s7": "MIPS saved registers. Preserved across function calls.",
    "$sp": "MIPS stack pointer register.",
    "$ra": "MIPS return address register. Holds address to return to after function call.",

    # x86 Specific
    "EAX/RAX": "Accumulator register. Often holds return values and intermediate results.",
    "EBX/RBX": "Base register. General purpose, preserved across calls.",
    "ECX/RCX": "Counter register. Often used for loop counters.",
    "EDX/RDX": "Data register. Used in multiplication/division.",
    "ESP/RSP": "Stack pointer. Points to top of stack.",
    "EBP/RBP": "Base pointer. Often points to current stack frame.",
}


# ============================================================================
# EXAMPLE PROGRAMS
# ============================================================================

EXAMPLES = {
    Architecture.MIPS: {
        "Hello World Setup": '''# MIPS: Setting up for Hello World
# In MIPS, we use syscalls for I/O
# syscall 4 prints a string

li $v0, 4        # Load syscall code for print_string
la $a0, 0x100    # Load address of string (example)
syscall          # Execute the syscall''',

        "Add Two Numbers": '''# MIPS: Adding two numbers
# Store them, add them, save result

li $t0, 25       # Load first number into $t0
li $t1, 17       # Load second number into $t1
add $t2, $t0, $t1 # Add: $t2 = $t0 + $t1
# Result: $t2 now contains 42''',

        "Multiply by Shifting": '''# MIPS: Multiply by powers of 2 using shifts
# Shifting left by N = multiplying by 2^N

li $t0, 5        # Load 5 into $t0
sll $t1, $t0, 1  # Shift left 1 = multiply by 2 (result: 10)
sll $t2, $t0, 2  # Shift left 2 = multiply by 4 (result: 20)
sll $t3, $t0, 3  # Shift left 3 = multiply by 8 (result: 40)''',

        "Memory Load/Store": '''# MIPS: Working with memory
# Load and store words

li $t0, 100      # Value to store
li $t1, 0        # Memory address
sw $t0, 0($t1)   # Store $t0 at address in $t1
lw $t2, 0($t1)   # Load from same address into $t2
# $t2 now contains 100''',

        "Simple Loop Counter": '''# MIPS: Decrementing counter (loop body)
# This shows the counter decrement part

li $t0, 5        # Initialize counter to 5
addi $t0, $t0, -1 # Decrement: $t0 = $t0 - 1
addi $t0, $t0, -1 # Decrement again
addi $t0, $t0, -1 # And again
# Counter went from 5 -> 4 -> 3 -> 2''',

        "Comparison Example": '''# MIPS: Comparing values
# Set on Less Than (SLT)

li $t0, 10       # First value
li $t1, 20       # Second value
slt $t2, $t0, $t1 # Is $t0 < $t1?
# $t2 = 1 (true, because 10 < 20)
slt $t3, $t1, $t0 # Is $t1 < $t0?
# $t3 = 0 (false, because 20 is not < 10)''',

        "Bitwise Operations": '''# MIPS: Bitwise AND, OR, XOR
# Useful for masks and flags

li $t0, 0b1100   # Binary: 1100 (decimal 12)
li $t1, 0b1010   # Binary: 1010 (decimal 10)
and $t2, $t0, $t1 # AND: 1000 (decimal 8)
or $t3, $t0, $t1  # OR:  1110 (decimal 14)
xor $t4, $t0, $t1 # XOR: 0110 (decimal 6)''',
    },

    Architecture.X86: {
        "Move and Add": '''# x86: Basic arithmetic
# Values go into 32-bit registers

mov eax, 10      ; Load 10 into EAX
mov ebx, 20      ; Load 20 into EBX
add eax, ebx     ; EAX = EAX + EBX
; EAX now contains 30''',

        "Zero a Register": '''# x86: Common idiom - XOR to zero
# XOR reg, reg is faster than MOV reg, 0

xor eax, eax     ; EAX = 0 (any value XOR itself = 0)
xor ebx, ebx     ; EBX = 0
; Both registers are now zero''',

        "Stack Operations": '''# x86: Using the stack
# PUSH saves, POP restores

mov eax, 42      ; Put value in EAX
push eax         ; Save EAX to stack
mov eax, 0       ; Destroy EAX value
pop eax          ; Restore EAX from stack
; EAX is back to 42''',

        "Increment/Decrement": '''# x86: INC and DEC
# Add or subtract 1

mov ecx, 5       ; ECX = 5
inc ecx          ; ECX = 6
inc ecx          ; ECX = 7
dec ecx          ; ECX = 6
; ECX ended at 6''',

        "Comparison": '''# x86: Compare and flags
# CMP sets flags for conditional jumps

mov eax, 10      ; First value
mov ebx, 10      ; Second value
cmp eax, ebx     ; Compare (sets Zero flag if equal)
; Zero flag is SET because 10 == 10''',
    },

    Architecture.X86_64: {
        "64-bit Registers": '''# x86-64: Using 64-bit registers
# R-prefix indicates 64-bit

mov rax, 10      ; 64-bit accumulator
mov rbx, 20      ; 64-bit base
add rax, rbx     ; 64-bit addition
; RAX = 30''',

        "New Registers": '''# x86-64: Additional registers R8-R15
# These don't exist in 32-bit x86

mov r8, 100      ; R8 = 100
mov r9, 200      ; R9 = 200
add r8, r9       ; R8 = R8 + R9
; R8 = 300''',

        "Stack Operations": '''# x86-64: 64-bit stack
# Stack pointer is RSP

mov rax, 0x1234  ; Value to save
push rax         ; Push 8 bytes
mov rax, 0       ; Clear RAX
pop rax          ; Restore 8 bytes
; RAX restored to 0x1234''',
    },

    Architecture.ARM: {
        "Move and Add": '''# ARM: Basic operations
# # prefix for immediate values

mov r0, #10      ; R0 = 10
mov r1, #20      ; R1 = 20
add r2, r0, r1   ; R2 = R0 + R1
; R2 = 30''',

        "Load Immediate": '''# ARM: Loading values
# LDR can load larger constants

mov r0, #255     ; Small immediate (8-bit)
ldr r1, =0x1234  ; Load any 32-bit value
; R0 = 255, R1 = 0x1234''',

        "Arithmetic": '''# ARM: Various arithmetic
# Three-operand format: dest, src1, src2

mov r0, #50      ; First operand
mov r1, #8       ; Second operand
add r2, r0, r1   ; R2 = R0 + R1 = 58
sub r3, r0, r1   ; R3 = R0 - R1 = 42
mul r4, r0, r1   ; R4 = R0 * R1 = 400''',

        "Comparison": '''# ARM: Compare instruction
# Sets flags for conditional execution

mov r0, #10      ; First value
mov r1, #20      ; Second value
cmp r0, r1       ; Compare R0 with R1
; Flags set: negative (because 10 - 20 < 0)''',
    }
}


# ============================================================================
# MAIN GUI APPLICATION
# ============================================================================

class AssemblyLearningApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Assembly Language Learning Simulator")
        self.root.geometry("1400x900")
        self.root.configure(bg=COLORS['bg_dark'])

        # Initialize simulator
        self.simulator = AssemblySimulator(Architecture.MIPS)
        self.current_line = 0
        self.code_lines = []
        self.animation_running = False

        # Custom programs storage
        self.custom_programs_file = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "my_programs.json"
        )
        self.custom_programs = self.load_custom_programs()

        # Configure styles
        self.setup_styles()

        # Create main layout
        self.create_layout()

        # Rebuild example menu to include custom programs
        self.rebuild_example_menu()

        # Load initial example
        self.load_example("Add Two Numbers")

    def setup_styles(self):
        """Configure ttk styles for dark theme"""
        style = ttk.Style()
        style.theme_use('clam')

        # Configure common elements
        style.configure('Dark.TFrame', background=COLORS['bg_dark'])
        style.configure('Medium.TFrame', background=COLORS['bg_medium'])
        style.configure('Light.TFrame', background=COLORS['bg_light'])

        style.configure('Title.TLabel',
                       background=COLORS['bg_dark'],
                       foreground=COLORS['accent'],
                       font=FONTS['title'])

        style.configure('Heading.TLabel',
                       background=COLORS['bg_medium'],
                       foreground=COLORS['text_bright'],
                       font=FONTS['heading'])

        style.configure('Dark.TLabel',
                       background=COLORS['bg_dark'],
                       foreground=COLORS['text'],
                       font=FONTS['small'])

        style.configure('Code.TLabel',
                       background=COLORS['bg_medium'],
                       foreground=COLORS['text'],
                       font=FONTS['code'])

        style.configure('Accent.TButton',
                       background=COLORS['accent'],
                       foreground=COLORS['text_bright'],
                       font=FONTS['small'],
                       padding=10)

        style.map('Accent.TButton',
                 background=[('active', COLORS['accent_hover'])])

    def create_layout(self):
        """Create the main application layout"""
        # Title bar
        title_frame = tk.Frame(self.root, bg=COLORS['bg_dark'], height=60)
        title_frame.pack(fill='x', padx=10, pady=10)

        title_label = tk.Label(title_frame,
                              text="ASSEMBLY LANGUAGE SIMULATOR",
                              font=FONTS['title'],
                              fg=COLORS['accent'],
                              bg=COLORS['bg_dark'])
        title_label.pack(side='left')

        # Architecture selector
        arch_frame = tk.Frame(title_frame, bg=COLORS['bg_dark'])
        arch_frame.pack(side='right')

        tk.Label(arch_frame, text="Architecture: ",
                fg=COLORS['text'], bg=COLORS['bg_dark'],
                font=FONTS['small']).pack(side='left')

        self.arch_var = tk.StringVar(value="MIPS")
        arch_menu = tk.OptionMenu(arch_frame, self.arch_var,
                                  "MIPS", "x86", "x86-64", "ARM",
                                  command=self.change_architecture)
        arch_menu.configure(bg=COLORS['bg_light'], fg=COLORS['text'],
                          font=FONTS['small'], highlightthickness=0)
        arch_menu['menu'].configure(bg=COLORS['bg_light'], fg=COLORS['text'])
        arch_menu.pack(side='left', padx=5)

        # Main content area
        main_frame = tk.Frame(self.root, bg=COLORS['bg_dark'])
        main_frame.pack(fill='both', expand=True, padx=10, pady=5)

        # Left panel - Code Editor
        left_panel = tk.Frame(main_frame, bg=COLORS['bg_medium'], width=450)
        left_panel.pack(side='left', fill='both', padx=5)
        left_panel.pack_propagate(False)

        self.create_code_panel(left_panel)

        # Middle panel - Visualization
        middle_panel = tk.Frame(main_frame, bg=COLORS['bg_dark'])
        middle_panel.pack(side='left', fill='both', expand=True, padx=5)

        self.create_visualization_panel(middle_panel)

        # Right panel - Glossary
        right_panel = tk.Frame(main_frame, bg=COLORS['bg_medium'], width=350)
        right_panel.pack(side='right', fill='both', padx=5)
        right_panel.pack_propagate(False)

        self.create_glossary_panel(right_panel)

    def create_code_panel(self, parent):
        """Create the code editor panel"""
        # Header
        header = tk.Frame(parent, bg=COLORS['bg_light'], height=40)
        header.pack(fill='x', padx=5, pady=5)

        tk.Label(header, text="CODE EDITOR",
                font=FONTS['heading'],
                fg=COLORS['instruction'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        # Example selector
        example_frame = tk.Frame(parent, bg=COLORS['bg_medium'])
        example_frame.pack(fill='x', padx=5)

        tk.Label(example_frame, text="Examples:",
                fg=COLORS['text_dim'], bg=COLORS['bg_medium'],
                font=FONTS['tiny']).pack(side='left', padx=5)

        self.example_var = tk.StringVar(value="Add Two Numbers")
        self.example_menu = tk.OptionMenu(example_frame, self.example_var,
                                          *EXAMPLES[Architecture.MIPS].keys(),
                                          command=self.load_example)
        self.example_menu.configure(bg=COLORS['bg_light'], fg=COLORS['text'],
                                   font=FONTS['tiny'], highlightthickness=0)
        self.example_menu['menu'].configure(bg=COLORS['bg_light'], fg=COLORS['text'])
        self.example_menu.pack(side='left', padx=5, pady=5)

        # Save and Delete buttons for custom programs
        self.save_btn = tk.Button(example_frame, text="SAVE",
                                 font=FONTS['tiny'],
                                 bg=COLORS['success'],
                                 fg=COLORS['bg_dark'],
                                 command=self.save_custom_program,
                                 width=6)
        self.save_btn.pack(side='left', padx=2)

        self.delete_btn = tk.Button(example_frame, text="DELETE",
                                   font=FONTS['tiny'],
                                   bg=COLORS['error'],
                                   fg=COLORS['text_bright'],
                                   command=self.delete_custom_program,
                                   width=6)
        self.delete_btn.pack(side='left', padx=2)

        # Code text area
        code_frame = tk.Frame(parent, bg=COLORS['bg_dark'])
        code_frame.pack(fill='both', expand=True, padx=5, pady=5)

        self.code_text = scrolledtext.ScrolledText(code_frame,
                                                   font=FONTS['code'],
                                                   bg=COLORS['bg_dark'],
                                                   fg=COLORS['text'],
                                                   insertbackground=COLORS['text'],
                                                   selectbackground=COLORS['accent'],
                                                   wrap='none',
                                                   height=15)
        self.code_text.pack(fill='both', expand=True)

        # Configure syntax highlighting tags
        self.code_text.tag_configure('instruction', foreground=COLORS['instruction'])
        self.code_text.tag_configure('register', foreground=COLORS['register'])
        self.code_text.tag_configure('comment', foreground=COLORS['text_dim'])
        self.code_text.tag_configure('number', foreground=COLORS['success'])
        self.code_text.tag_configure('current_line', background=COLORS['bg_light'])

        # Bind for syntax highlighting
        self.code_text.bind('<KeyRelease>', self.highlight_syntax)

        # Control buttons
        button_frame = tk.Frame(parent, bg=COLORS['bg_medium'])
        button_frame.pack(fill='x', padx=5, pady=10)

        self.step_btn = tk.Button(button_frame, text="STEP",
                                 font=FONTS['subheading'],
                                 bg=COLORS['success'],
                                 fg=COLORS['bg_dark'],
                                 command=self.step_execution,
                                 width=8)
        self.step_btn.pack(side='left', padx=5)

        self.run_btn = tk.Button(button_frame, text="RUN ALL",
                                font=FONTS['subheading'],
                                bg=COLORS['accent'],
                                fg=COLORS['text_bright'],
                                command=self.run_all,
                                width=8)
        self.run_btn.pack(side='left', padx=5)

        self.reset_btn = tk.Button(button_frame, text="RESET",
                                  font=FONTS['subheading'],
                                  bg=COLORS['warning'],
                                  fg=COLORS['bg_dark'],
                                  command=self.reset_simulation,
                                  width=8)
        self.reset_btn.pack(side='left', padx=5)

        # Explanation panel
        exp_header = tk.Frame(parent, bg=COLORS['bg_light'])
        exp_header.pack(fill='x', padx=5, pady=(10, 0))

        tk.Label(exp_header, text="EXPLANATION",
                font=FONTS['subheading'],
                fg=COLORS['data_flow'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        self.explanation_text = scrolledtext.ScrolledText(parent,
                                                          font=FONTS['small'],
                                                          bg=COLORS['bg_dark'],
                                                          fg=COLORS['text'],
                                                          height=8,
                                                          wrap='word')
        self.explanation_text.pack(fill='both', padx=5, pady=5)
        self.explanation_text.tag_configure('data_flow', foreground=COLORS['data_flow'], font=FONTS['subheading'])
        self.explanation_text.tag_configure('highlight', foreground=COLORS['highlight'])

    def create_visualization_panel(self, parent):
        """Create the CPU visualization panel"""
        # Registers section
        reg_frame = tk.Frame(parent, bg=COLORS['bg_medium'])
        reg_frame.pack(fill='both', expand=True, pady=5)

        reg_header = tk.Frame(reg_frame, bg=COLORS['bg_light'])
        reg_header.pack(fill='x')

        tk.Label(reg_header, text="REGISTERS",
                font=FONTS['heading'],
                fg=COLORS['register'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        # Register display - using canvas for visual appeal
        self.reg_canvas = tk.Canvas(reg_frame,
                                   bg=COLORS['bg_medium'],
                                   highlightthickness=0)
        self.reg_canvas.pack(fill='both', expand=True, padx=5, pady=5)

        # Memory section
        mem_frame = tk.Frame(parent, bg=COLORS['bg_medium'])
        mem_frame.pack(fill='both', expand=True, pady=5)

        mem_header = tk.Frame(mem_frame, bg=COLORS['bg_light'])
        mem_header.pack(fill='x')

        tk.Label(mem_header, text="MEMORY",
                font=FONTS['heading'],
                fg=COLORS['memory'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        self.mem_canvas = tk.Canvas(mem_frame,
                                   bg=COLORS['bg_medium'],
                                   highlightthickness=0,
                                   height=200)
        self.mem_canvas.pack(fill='both', expand=True, padx=5, pady=5)

        # Data flow animation area
        flow_frame = tk.Frame(parent, bg=COLORS['bg_medium'], height=100)
        flow_frame.pack(fill='x', pady=5)
        flow_frame.pack_propagate(False)

        flow_header = tk.Frame(flow_frame, bg=COLORS['bg_light'])
        flow_header.pack(fill='x')

        tk.Label(flow_header, text="DATA FLOW",
                font=FONTS['heading'],
                fg=COLORS['data_flow'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        self.flow_label = tk.Label(flow_frame,
                                   text="Execute an instruction to see data flow",
                                   font=FONTS['subheading'],
                                   fg=COLORS['text_dim'],
                                   bg=COLORS['bg_medium'])
        self.flow_label.pack(expand=True)

        # Initial register display
        self.update_register_display()
        self.update_memory_display()

    def create_glossary_panel(self, parent):
        """Create the glossary/terminology panel"""
        header = tk.Frame(parent, bg=COLORS['bg_light'])
        header.pack(fill='x', padx=5, pady=5)

        tk.Label(header, text="GLOSSARY",
                font=FONTS['heading'],
                fg=COLORS['accent'],
                bg=COLORS['bg_light']).pack(side='left', padx=10, pady=5)

        # Search box
        search_frame = tk.Frame(parent, bg=COLORS['bg_medium'])
        search_frame.pack(fill='x', padx=5, pady=5)

        tk.Label(search_frame, text="Search:",
                fg=COLORS['text_dim'], bg=COLORS['bg_medium'],
                font=FONTS['tiny']).pack(side='left', padx=5)

        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', self.filter_glossary)
        search_entry = tk.Entry(search_frame,
                               textvariable=self.search_var,
                               font=FONTS['small'],
                               bg=COLORS['bg_dark'],
                               fg=COLORS['text'],
                               insertbackground=COLORS['text'])
        search_entry.pack(side='left', fill='x', expand=True, padx=5)

        # Glossary list
        self.glossary_text = scrolledtext.ScrolledText(parent,
                                                       font=FONTS['small'],
                                                       bg=COLORS['bg_dark'],
                                                       fg=COLORS['text'],
                                                       wrap='word')
        self.glossary_text.pack(fill='both', expand=True, padx=5, pady=5)

        self.glossary_text.tag_configure('term',
                                         foreground=COLORS['accent'],
                                         font=FONTS['subheading'])
        self.glossary_text.tag_configure('definition',
                                         foreground=COLORS['text'])

        # Populate glossary
        self.populate_glossary()

    def populate_glossary(self, filter_text=""):
        """Populate the glossary with terms"""
        self.glossary_text.config(state='normal')
        self.glossary_text.delete(1.0, 'end')

        for term, definition in sorted(GLOSSARY.items()):
            if filter_text.lower() in term.lower() or filter_text.lower() in definition.lower():
                self.glossary_text.insert('end', f"{term}\n", 'term')
                self.glossary_text.insert('end', f"{definition}\n\n", 'definition')

        self.glossary_text.config(state='disabled')

    def filter_glossary(self, *args):
        """Filter glossary based on search"""
        self.populate_glossary(self.search_var.get())

    def change_architecture(self, arch_name):
        """Switch to a different architecture"""
        arch_map = {
            "MIPS": Architecture.MIPS,
            "x86": Architecture.X86,
            "x86-64": Architecture.X86_64,
            "ARM": Architecture.ARM
        }

        arch = arch_map.get(arch_name, Architecture.MIPS)
        self.simulator.set_architecture(arch)

        # Rebuild example menu with built-in and custom programs
        self.rebuild_example_menu()

        # Load first example
        first_example = list(EXAMPLES[arch].keys())[0]
        self.example_var.set(first_example)
        self.load_example(first_example)

        self.reset_simulation()

    def load_custom_programs(self) -> dict:
        """Load custom programs from JSON file"""
        if os.path.exists(self.custom_programs_file):
            try:
                with open(self.custom_programs_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}

    def save_custom_programs_to_file(self):
        """Save custom programs to JSON file"""
        try:
            with open(self.custom_programs_file, 'w') as f:
                json.dump(self.custom_programs, f, indent=2)
        except IOError as e:
            messagebox.showerror("Error", f"Could not save programs: {e}")

    def rebuild_example_menu(self):
        """Rebuild the example menu with built-in and custom programs"""
        arch = self.simulator.architecture
        arch_name = arch.value  # "MIPS", "x86", etc.

        self.example_menu['menu'].delete(0, 'end')

        # Add built-in examples
        self.example_menu['menu'].add_command(
            label="-- BUILT-IN --",
            state='disabled'
        )
        for example_name in EXAMPLES[arch].keys():
            self.example_menu['menu'].add_command(
                label=f"  {example_name}",
                command=lambda n=example_name: self.load_example(n)
            )

        # Add custom programs for this architecture
        custom_for_arch = self.custom_programs.get(arch_name, {})
        if custom_for_arch:
            self.example_menu['menu'].add_separator()
            self.example_menu['menu'].add_command(
                label="-- MY PROGRAMS --",
                state='disabled'
            )
            for prog_name in custom_for_arch.keys():
                self.example_menu['menu'].add_command(
                    label=f"  {prog_name}",
                    command=lambda n=prog_name: self.load_example(n)
                )

    def save_custom_program(self):
        """Save current code as a custom program"""
        code = self.code_text.get('1.0', 'end').strip()
        if not code:
            messagebox.showwarning("Empty Code", "There's no code to save!")
            return

        # Ask for program name
        name = simpledialog.askstring(
            "Save Program",
            "Enter a name for your program:",
            parent=self.root
        )

        if not name:
            return

        name = name.strip()
        if not name:
            messagebox.showwarning("Invalid Name", "Please enter a valid name.")
            return

        # Check if name conflicts with built-in examples
        arch = self.simulator.architecture
        if name in EXAMPLES.get(arch, {}):
            messagebox.showwarning(
                "Name Conflict",
                f"'{name}' is a built-in example name. Please choose a different name."
            )
            return

        arch_name = arch.value

        # Check if overwriting existing custom program
        if arch_name in self.custom_programs and name in self.custom_programs[arch_name]:
            if not messagebox.askyesno(
                "Overwrite?",
                f"'{name}' already exists. Overwrite it?"
            ):
                return

        # Save the program
        if arch_name not in self.custom_programs:
            self.custom_programs[arch_name] = {}

        self.custom_programs[arch_name][name] = code
        self.save_custom_programs_to_file()

        # Rebuild menu and select the new program
        self.rebuild_example_menu()
        self.example_var.set(name)

        messagebox.showinfo("Saved", f"Program '{name}' saved successfully!")

    def delete_custom_program(self):
        """Delete the currently selected custom program"""
        current_name = self.example_var.get().strip()
        arch = self.simulator.architecture
        arch_name = arch.value

        # Check if it's a custom program
        if arch_name not in self.custom_programs or current_name not in self.custom_programs[arch_name]:
            messagebox.showwarning(
                "Cannot Delete",
                "You can only delete custom programs (not built-in examples)."
            )
            return

        # Confirm deletion
        if not messagebox.askyesno(
            "Delete Program?",
            f"Are you sure you want to delete '{current_name}'?"
        ):
            return

        # Delete and save
        del self.custom_programs[arch_name][current_name]
        if not self.custom_programs[arch_name]:
            del self.custom_programs[arch_name]

        self.save_custom_programs_to_file()

        # Rebuild menu and load first built-in example
        self.rebuild_example_menu()
        first_example = list(EXAMPLES[arch].keys())[0]
        self.example_var.set(first_example)
        self.load_example(first_example)

        messagebox.showinfo("Deleted", f"Program '{current_name}' deleted.")

    def load_example(self, example_name):
        """Load an example program (built-in or custom)"""
        # Strip leading spaces from menu formatting
        example_name = example_name.strip()
        arch = self.simulator.architecture
        arch_name = arch.value

        # Check built-in examples first
        if example_name in EXAMPLES.get(arch, {}):
            code = EXAMPLES[arch][example_name]
            self.example_var.set(example_name)
            self.code_text.delete(1.0, 'end')
            self.code_text.insert(1.0, code)
            self.highlight_syntax()
            self.reset_simulation()
            return

        # Check custom programs
        if arch_name in self.custom_programs and example_name in self.custom_programs[arch_name]:
            code = self.custom_programs[arch_name][example_name]
            self.example_var.set(example_name)
            self.code_text.delete(1.0, 'end')
            self.code_text.insert(1.0, code)
            self.highlight_syntax()
            self.reset_simulation()

    def highlight_syntax(self, event=None):
        """Apply syntax highlighting to code"""
        # Remove existing tags
        for tag in ['instruction', 'register', 'comment', 'number']:
            self.code_text.tag_remove(tag, '1.0', 'end')

        content = self.code_text.get('1.0', 'end')

        # Highlight comments
        for match in re.finditer(r'[#;].*$', content, re.MULTILINE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.code_text.tag_add('comment', start, end)

        # Highlight instructions
        instructions = r'\b(add|addi|sub|mul|div|and|or|xor|sll|srl|li|la|move|lw|sw|slt|slti|beq|bne|j|jal|jr|syscall|mov|push|pop|lea|cmp|inc|dec|jmp|je|jne|call|ret|nop|ldr|str|b|bl|bx)\b'
        for match in re.finditer(instructions, content, re.IGNORECASE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.code_text.tag_add('instruction', start, end)

        # Highlight registers
        registers = r'(\$\w+|\b[er][abcd]x\b|\b[er]?[sd]i\b|\b[er]?[sb]p\b|\b[er]?ip\b|\br[0-9]+\b|\bpc\b|\blr\b|\bsp\b)'
        for match in re.finditer(registers, content, re.IGNORECASE):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.code_text.tag_add('register', start, end)

        # Highlight numbers
        for match in re.finditer(r'\b(0x[0-9a-fA-F]+|0b[01]+|\d+)\b|#\d+', content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.code_text.tag_add('number', start, end)

    def update_register_display(self):
        """Update the register visualization"""
        self.reg_canvas.delete('all')

        registers = self.simulator.state.registers
        arch_info = AssemblySimulator.ARCHITECTURES[self.simulator.architecture]

        # Calculate layout
        canvas_width = self.reg_canvas.winfo_width() or 400
        cols = 4
        col_width = canvas_width // cols
        row_height = 30
        padding = 5

        for i, (reg, value) in enumerate(registers.items()):
            col = i % cols
            row = i // cols

            x = col * col_width + padding
            y = row * row_height + padding

            # Highlight recently modified register
            if reg == self.simulator.last_modified_register:
                bg_color = COLORS['highlight']
                text_color = COLORS['text_bright']
            else:
                bg_color = COLORS['bg_light']
                text_color = COLORS['register']

            # Draw register box
            self.reg_canvas.create_rectangle(
                x, y, x + col_width - 10, y + row_height - 5,
                fill=bg_color, outline=COLORS['register']
            )

            # Draw register name and value
            display_val = f"{value}" if abs(value) < 1000 else f"0x{value:X}"
            self.reg_canvas.create_text(
                x + 5, y + row_height // 2,
                text=f"{reg}:",
                anchor='w',
                fill=text_color,
                font=FONTS['tiny']
            )
            self.reg_canvas.create_text(
                x + col_width - 15, y + row_height // 2,
                text=display_val,
                anchor='e',
                fill=COLORS['text_bright'],
                font=FONTS['tiny']
            )

    def update_memory_display(self):
        """Update the memory visualization"""
        self.mem_canvas.delete('all')

        memory = self.simulator.state.memory

        # Show memory as a grid
        canvas_width = self.mem_canvas.winfo_width() or 400
        cols = 8
        col_width = canvas_width // cols
        row_height = 25

        addresses = sorted([a for a in memory.keys() if a < 64])  # Show first 64 bytes

        for i, addr in enumerate(addresses[:32]):
            col = i % cols
            row = i // cols

            x = col * col_width + 5
            y = row * row_height + 5

            value = memory.get(addr, 0)

            # Highlight recently modified memory
            if addr == self.simulator.last_modified_memory:
                bg_color = COLORS['highlight']
            else:
                bg_color = COLORS['bg_light'] if value != 0 else COLORS['bg_dark']

            # Draw memory cell
            self.mem_canvas.create_rectangle(
                x, y, x + col_width - 5, y + row_height - 3,
                fill=bg_color, outline=COLORS['memory']
            )

            # Address label
            self.mem_canvas.create_text(
                x + col_width // 2, y + 8,
                text=f"[{addr}]",
                fill=COLORS['text_dim'],
                font=('Consolas', 8)
            )

            # Value
            self.mem_canvas.create_text(
                x + col_width // 2, y + row_height - 8,
                text=str(value) if value != 0 else "0",
                fill=COLORS['text_bright'] if value != 0 else COLORS['text_dim'],
                font=FONTS['tiny']
            )

    def step_execution(self):
        """Execute one instruction"""
        code = self.code_text.get('1.0', 'end')
        lines = [l.strip() for l in code.split('\n')]

        # Skip empty lines and comments
        while self.current_line < len(lines):
            line = lines[self.current_line]
            if line and not line.startswith('#') and not line.startswith(';'):
                break
            self.current_line += 1

        if self.current_line >= len(lines):
            self.show_explanation("Program complete! All instructions executed.\nClick RESET to run again.")
            return

        instruction = lines[self.current_line]

        # Highlight current line in editor
        self.code_text.tag_remove('current_line', '1.0', 'end')
        line_start = f"{self.current_line + 1}.0"
        line_end = f"{self.current_line + 1}.end"
        self.code_text.tag_add('current_line', line_start, line_end)
        self.code_text.see(line_start)

        # Execute instruction
        success, explanation = self.simulator.execute_instruction(instruction)

        # Update displays
        self.update_register_display()
        self.update_memory_display()

        # Show explanation
        self.show_explanation(f"Line {self.current_line + 1}: {instruction}\n\n{explanation}")

        # Update data flow display
        if "DATA FLOW:" in explanation:
            flow_line = [l for l in explanation.split('\n') if 'DATA FLOW:' in l]
            if flow_line:
                self.flow_label.config(text=flow_line[0], fg=COLORS['data_flow'])

        self.current_line += 1

    def run_all(self):
        """Run all instructions with animation"""
        self.reset_simulation()
        self.animation_running = True
        self.animate_execution()

    def animate_execution(self):
        """Animate step-by-step execution"""
        if not self.animation_running:
            return

        code = self.code_text.get('1.0', 'end')
        lines = [l.strip() for l in code.split('\n')]

        # Skip empty lines and find next executable
        while self.current_line < len(lines):
            line = lines[self.current_line]
            if line and not line.startswith('#') and not line.startswith(';'):
                break
            self.current_line += 1

        if self.current_line >= len(lines):
            self.animation_running = False
            self.show_explanation("Program complete! All instructions executed.\nClick RESET to run again.")
            return

        self.step_execution()

        # Schedule next step
        self.root.after(1000, self.animate_execution)

    def reset_simulation(self):
        """Reset the simulation state"""
        self.animation_running = False
        self.simulator.reset()
        self.current_line = 0

        self.code_text.tag_remove('current_line', '1.0', 'end')
        self.update_register_display()
        self.update_memory_display()

        self.explanation_text.config(state='normal')
        self.explanation_text.delete(1.0, 'end')
        self.explanation_text.insert('end', "Ready to execute. Click STEP to run one instruction at a time, or RUN ALL to animate execution.")
        self.explanation_text.config(state='disabled')

        self.flow_label.config(text="Execute an instruction to see data flow", fg=COLORS['text_dim'])

    def show_explanation(self, text):
        """Display explanation text"""
        self.explanation_text.config(state='normal')
        self.explanation_text.delete(1.0, 'end')

        # Highlight DATA FLOW lines
        for line in text.split('\n'):
            if 'DATA FLOW:' in line:
                self.explanation_text.insert('end', line + '\n', 'data_flow')
            else:
                self.explanation_text.insert('end', line + '\n')

        self.explanation_text.config(state='disabled')

    def run(self):
        """Start the application"""
        # Center window
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

        # Start main loop
        self.root.mainloop()


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    app = AssemblyLearningApp()
    app.run()
