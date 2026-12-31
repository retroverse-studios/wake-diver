; The rooms: the dive (0), with its own kernel (cart_fixed.inc), how to play (1), and the last dive's log
; as a QR code (2). Each wreck's rules have a start and work of their own, which InitAny and WorkAny go to.
RoomSlice  .byte SL_MENU, SL_HOW, SL_CODE
RoomInitLo .byte <(InitAny-1), <(HowInit-1), <(CodeInit-1)
RoomInitHi .byte >(InitAny-1), >(HowInit-1), >(CodeInit-1)
RoomWorkLo .byte <(WorkAny-1), <(HowWork-1), <(CodeWork-1)
RoomWorkHi .byte >(WorkAny-1), >(HowWork-1), >(CodeWork-1)
RoomKernLo .byte <(WkKernel-1), <(HowKernel-1), <(CodeKern-1)
RoomKernHi .byte >(WkKernel-1), >(HowKernel-1), >(CodeKern-1)
