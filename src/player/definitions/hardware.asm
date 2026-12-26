; ============================================================================
;  Registers of the C64 and the EasyFlash cartridge
; ============================================================================

; ---- video chip (VIC-II)
SPRITE_X                = $d000         ; x and y of the 8 sprites alternate
SPRITE_Y                = $d001
SPRITE_X_HIGH           = $d010         ; bit 8 of the x positions
VIC_CONTROL             = $d011         ; mode, picture on/off, bit 8 of the raster line
VIC_RASTER              = $d012
SPRITE_ENABLE           = $d015
VIC_CONTROL_2           = $d016
SPRITE_DOUBLE_HEIGHT    = $d017
VIC_MEMORY              = $d018         ; position of screen and bitmap
VIC_IRQ_STATUS          = $d019
VIC_IRQ_ENABLE          = $d01a
SPRITE_DOUBLE_WIDTH     = $d01d
BORDER_COLOUR           = $d020
BACKGROUND_COLOUR       = $d021
SPRITE_COLOUR           = $d027

COLOUR_MEMORY           = $d800
SPRITE_POINTERS         = $03f8         ; offset in the screen memory

PICTURE_OFF             = $0b           ; for VIC_CONTROL
MULTICOLOUR_40_COLUMNS  = $18           ; for VIC_CONTROL_2

; ---- sound chip (SID)
SID                     = $d400
VOICE_1_PITCH           = $d401         ; high byte
VOICE_1_CONTROL         = $d404
VOICE_1_ATTACK_DECAY    = $d405
VOICE_2_PITCH           = $d408
VOICE_2_CONTROL         = $d40b
VOICE_2_ATTACK_DECAY    = $d40c
VOICE_3_PITCH           = $d40f
VOICE_3_CONTROL         = $d412
VOICE_3_SUSTAIN_RELEASE = $d414
FILTER_CUTOFF           = $d416         ; high byte
FILTER_ROUTING          = $d417
FILTER_MODE_VOLUME      = $d418

NOISE_OFF               = $80           ; for the control registers of the voices
NOISE_ON                = $81

; ---- timers and ports (CIA)
KEYBOARD_COLUMNS        = $dc00
KEYBOARD_ROWS           = $dc01
KEYBOARD_COLUMNS_DIR    = $dc02
KEYBOARD_ROWS_DIR       = $dc03
TIMER_A                 = $dc04
TIMER_A_HIGH            = $dc05
CIA1_IRQ_CONTROL        = $dc0d
TIMER_A_CONTROL         = $dc0e
VIC_BANK                = $dd00         ; which 16K the video chip sees
VIC_BANK_DIR            = $dd02
CIA2_IRQ_CONTROL        = $dd0d

DISABLE_ALL_IRQS        = $7f           ; for the IRQ control registers
START_TIMER             = $11           ; for TIMER_A_CONTROL

; ---- memory configuration and vectors
CPU_PORT                = $01
RAM_AND_IO              = $35           ; for CPU_PORT: no ROMs

KERNAL_IRQ_VECTOR       = $0314
KERNAL_NMI_VECTOR       = $0318
CPU_NMI_VECTOR          = $fffa
CPU_IRQ_VECTOR          = $fffe

ROM_BANK                = $de00         ; EasyFlash: bank visible at $8000-$bfff

; ---- colours
BLACK                   = 0
YELLOW                  = 7
BROWN                   = 9
