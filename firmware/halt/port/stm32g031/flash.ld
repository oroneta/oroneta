/* 64 KB of flash: program 0 to 57 KB, page 29 the key of the pair, pages 30 and 31 what is kept */
MEMORY { FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 58K  RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 8K }
_stack = ORIGIN(RAM) + LENGTH(RAM);
ENTRY(reset)
SECTIONS {
  .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
  .data : { _data = .; *(.data*) . = ALIGN(4); _edata = .; } > RAM AT > FLASH
  _load = LOADADDR(.data);
  .bss (NOLOAD) : { _bss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .; } > RAM
}
