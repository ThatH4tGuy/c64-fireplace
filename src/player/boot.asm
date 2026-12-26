; ============================================================================
;  Start-up code of the EasyFlash cartridge
; ============================================================================
;  After a reset the cartridge is in ultimax mode: bank 0 is visible at $e000,
;  including the reset vector, and most of the RAM is not. So a small routine
;  is copied to $0200, which switches to the normal mode, copies the player to
;  RAM and starts it.
;
;  Hold down the C= key during the reset to start BASIC instead.
; ============================================================================
        !cpu 6510
        !to "build/boot.bin", plain

        !source "src/player/definitions/hardware.asm"

CPU_PORT_DIR            = $00
CARTRIDGE_MODE          = $de02
MODE_16K                = $07           ; for CARTRIDGE_MODE, with the LED off
MODE_OFF                = $04
ALL_ROMS                = $37           ; for CPU_PORT
KERNAL_RESET            = $fffc
LAST_KEYBOARD_COLUMN    = %01111111
KEY_COMMODORE           = %00100000

RAM_CODE                = $0200
ROM_PLAYER              = $8000
PLAYER                  = $0800
PLAYER_SIZE             = $0c00

        * = $e000
!zone reset
reset   sei
        cld
        ldx #$ff
        txs
        lda #8
        sta VIC_CONTROL_2       ; wakes up the refresh of the RAM
.wait_for_ram
        sta $0100,x
        dex
        bne .wait_for_ram
        ldx #ram_code_end - ram_code - 1
.copy_ram_code
        lda ram_code,x
        sta RAM_CODE,x
        dex
        bpl .copy_ram_code
        jmp RAM_CODE

; ----------------------------------------------------------------------------
ram_code
!pseudopc RAM_CODE {
        lda #ALL_ROMS
        sta CPU_PORT
        lda #$2f
        sta CPU_PORT_DIR
        lda #MODE_16K
        sta CARTRIDGE_MODE
        lda #0
        sta ROM_BANK

        lda #LAST_KEYBOARD_COLUMN
        sta KEYBOARD_COLUMNS
        ldx #$ff
        stx KEYBOARD_COLUMNS_DIR
        inx
        stx KEYBOARD_ROWS_DIR
        lda KEYBOARD_ROWS
        and #KEY_COMMODORE
        beq .start_basic

        ldy #>PLAYER_SIZE       ; X is 0
.load   lda ROM_PLAYER,x
.store  sta PLAYER,x
        inx
        bne .load
        inc .load + 2
        inc .store + 2
        dey
        bne .load
        jmp PLAYER

.start_basic
        lda #MODE_OFF
        sta CARTRIDGE_MODE
        jmp (KERNAL_RESET)
}
ram_code_end

ignore_interrupt
        rti

        !align $ffff, $fffa, $ff
        !word ignore_interrupt, reset, ignore_interrupt
