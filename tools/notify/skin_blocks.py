"""Skin widget blocks for the notifications (1.5.0), appended to the end of a skin.ini:
  python3 tools/notify/skin_blocks.py eft|vanilla  (prints the block; the EFT file uses CRLF line ends)"""
import sys
def eft():
    o=[]
    def w(name, **kv):
        o.append('[%s]' % name)
        for k,v in kv.items():
            o.append('%s=%s' % (k, v))
        o.append('')
    o.append('; ---- (1.5.0) notifications: the game\'s corner messages as cards (top left, newest on top), the quest tracker')
    o.append('; (right, under the clock) and the task banner (top). FORESKIN draws the messages because HideStock has Messages;')
    o.append('; Config\\FORESKIN\\Notify.ini says when it takes them over (Smooth Notifications installed = it steps back unless')
    o.append('; Takeover=Force), which card a message becomes, colours (Hue: 0 white, 0.33 green, 0.67 amber, 1 red) and times.')
    o.append('')
    HUE='@Bone > 120,190,95 > @Amber > @Danger by Ntf%dHue'
    for i in range(4):
        if i==0:
            o.append('; card %d (slot 0 = the newest). Ntf%dOn while shown, Ntf%dRatio drains to 0, Ntf%dSpin while a save runs' % (i,i,i,i))
        w('NtfCard%d'%i, Widget='Rect', Anchor='TopLeft', Pivot='TopLeft', X='40', Y=str(40+i*60), Depth='20',
          Size='520x52', Fill='10,12,14,205', ShowWhen='Ntf%dOn'%i, FadeIn='0.15', FadeOut='0.25', Enabled='1', Immersive='1')
        w('NtfStrip%d'%i, Widget='Rect', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='0', Y='0', Depth='21',
          Size='4x52', Fill=HUE%i, Enabled='1', Immersive='0')
        w('NtfIcon%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='16', Y='0', Depth='21',
          Size='32x32', Source='Ntf%dIcon'%i, Color='@Bone', ShowWhen='!Ntf%dSpin'%i, Enabled='1', Immersive='1')
        w('NtfSpin%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='16', Y='0', Depth='21',
          Size='32x32', Texture='lib:notify/spin_#.dds', Frames='12', Frame='NtfSpin', Color='@Amber', ShowWhen='Ntf%dSpin'%i,
          Enabled='1', Immersive='1')
        w('NtfTitle%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='62', Y='10 if Ntf%dHasSub else 19'%i,
          Depth='22', Text='{Ntf%dTitle}'%i, Font='27', Size='19', Align='Left', Color='@Bone', Shadow='1', Enabled='1', Immersive='0')
        w('NtfSub%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='62', Y='30', Depth='22',
          Text='{Ntf%dSub}'%i, Font='27', Size='15', Align='Left', Color='140,145,150', Shadow='1', ShowWhen='Ntf%dHasSub'%i,
          Enabled='1', Immersive='1')
        w('NtfBar%d'%i, Widget='Bar', Parent='NtfCard%d'%i, Anchor='BottomLeft', Pivot='BottomLeft', X='4', Y='0', Depth='22',
          Size='516x3', Value='Ntf%dRatio'%i, Fill='208,214,220,170', EmptyColor='0,0,0,0', Enabled='1', Immersive='0')
    o.append('; the quest tracker: the active quest and up to 5 objectives (open ones first). QstShow: Notify.ini TrackerMode')
    o.append('; (Flash = a few seconds after a change and while TrackerKey, J, is held)')
    w('NtfQuest', Widget='Rect', Anchor='TopRight', Pivot='TopRight', X='-48', Y='190', Depth='20', Size='460x200',
      Fill='0,0,0,0', ShowWhen='QstShow & Opt.NtfTracker', FadeIn='0.3', FadeOut='0.8', Enabled='1', Immersive='1')
    w('NtfQuestName', Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='0', Y='0', Depth='22', Text='{QstNameUp}',
      Font='27', Size='21', Align='Right', Color='@Bone', Shadow='1', Enabled='1', Immersive='0')
    w('NtfQuestLine', Widget='Rect', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y='32', Depth='21',
      Size='460x2', Fill='208,214,220,140', Enabled='1', Immersive='0')
    for i in range(5):
        y=44+i*30
        w('NtfQuestBox%d'%i, Widget='Icon', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y=str(y), Depth='22',
          Size='18x18', Texture='lib:notify/box_#.dds', Frames='2', Frame='Qst%dDone'%i,
          Color='120,190,95 if Qst%dDone else @Bone'%i, ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
        w('NtfQuestRow%d'%i, Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='-28', Y=str(y-2), Depth='22',
          Text='{Qst%dText}'%i, Font='27', Size='17', Align='Right', Color='120,124,128 if Qst%dDone else @Bone'%i, Shadow='1',
          ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
    o.append('; the task banner: a quest completed (NtfBKind 1) or failed (2), Notify.ini Banner / BannerSeconds')
    w('NtfBanner', Widget='Rect', Anchor='Top', Pivot='Top', X='0', Y='170', Depth='24', Size='620x92',
      Fill='10,12,14,190', ShowWhen='NtfBOn & Opt.NtfBanner', FadeIn='0.25', FadeOut='0.7', Enabled='1', Immersive='1')
    w('NtfBannerTop', Widget='Rect', Parent='NtfBanner', Anchor='Top', Pivot='Top', X='0', Y='0', Depth='25', Size='620x3',
      Fill='@Danger if NtfBKind == 2 else 120,190,95', Enabled='1', Immersive='0')
    w('NtfBannerTitle', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='14', Depth='26', Text='{NtfBTitle}',
      Font='28', Size='30', Align='Center', Color='@Danger if NtfBKind == 2 else 120,190,95', Shadow='2', Enabled='1', Immersive='0')
    w('NtfBannerName', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='56', Depth='26', Text='{NtfBNameUp}',
      Font='27', Size='19', Align='Center', Color='@Bone', Shadow='1', Enabled='1', Immersive='0')
    sys.stdout.write('\n'.join(o))
def vanilla():
    o=[]
    def w(name, **kv):
        o.append('[%s]' % name)
        for k,v in kv.items():
            o.append('%s=%s' % (k, v))
        o.append('')
    o.append('; ---- (1.5.0) notifications, in the game\'s colours. The cards show only when HideStock has Messages (then FORESKIN')
    o.append('; draws the game\'s corner messages - Config\\FORESKIN\\Notify.ini); the quest tracker and the task banner are')
    o.append('; options (Options page, off by default: the game shows its own quest messages).')
    o.append('')
    HUE="@Alt if Ntf%dHue > 0.9 else @Hud"
    for i in range(4):
        w('NtfCard%d'%i, Widget='Rect', Anchor='TopLeft', Pivot='TopLeft', X='28', Y=str(28+i*40), Depth='20',
          Size='350x35', Fill='0,0,0,150', ShowWhen='Ntf%dOn'%i, FadeIn='0.15', FadeOut='0.25', Enabled='1', Immersive='1')
        w('NtfStrip%d'%i, Widget='Rect', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='0', Y='0', Depth='21',
          Size='3x35', Fill=HUE%i, Enabled='1', Immersive='0')
        w('NtfIcon%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='10', Y='0', Depth='21',
          Size='24x24', Source='Ntf%dIcon'%i, Color='@Hud', ShowWhen='!Ntf%dSpin'%i, Enabled='1', Immersive='1')
        w('NtfSpin%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='10', Y='0', Depth='21',
          Size='24x24', Texture='lib:notify/spin_#.dds', Frames='12', Frame='NtfSpin', Color='@Hud', ShowWhen='Ntf%dSpin'%i,
          Enabled='1', Immersive='1')
        w('NtfTitle%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='42', Y='6 if Ntf%dHasSub else 12'%i,
          Depth='22', Text='{Ntf%dTitle}'%i, Font='7', Size='15', Align='Left', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
        w('NtfSub%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='42', Y='20', Depth='22',
          Text='{Ntf%dSub}'%i, Font='7', Size='12', Align='Left', Color='@Dim', Shadow='0', ShowWhen='Ntf%dHasSub'%i,
          Enabled='1', Immersive='1')
        w('NtfBar%d'%i, Widget='Bar', Parent='NtfCard%d'%i, Anchor='BottomLeft', Pivot='BottomLeft', X='3', Y='0', Depth='22',
          Size='347x2', Value='Ntf%dRatio'%i, Fill='@Hud', EmptyColor='0,0,0,0', Enabled='1', Immersive='0')
    w('NtfQuest', Widget='Rect', Anchor='TopRight', Pivot='TopRight', X='-32', Y='40', Depth='20', Size='310x140',
      Fill='0,0,0,0', ShowWhen='QstShow & Opt.NtfTracker', FadeIn='0.3', FadeOut='0.8', Enabled='1', Immersive='1')
    w('NtfQuestName', Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='0', Y='0', Depth='22', Text='{QstName}',
      Font='7', Size='15', Align='Right', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
    w('NtfQuestLine', Widget='Rect', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y='21', Depth='21',
      Size='310x1', Fill='@Hud', Enabled='1', Immersive='0')
    for i in range(5):
        y=28+i*20
        w('NtfQuestBox%d'%i, Widget='Icon', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y=str(y), Depth='22',
          Size='12x12', Texture='lib:notify/box_#.dds', Frames='2', Frame='Qst%dDone'%i, Color='@Hud', ShowWhen='Qst%dOn'%i,
          Enabled='1', Immersive='1')
        w('NtfQuestRow%d'%i, Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='-18', Y=str(y-2), Depth='22',
          Text='{Qst%dText}'%i, Font='7', Size='12', Align='Right', Color='@Dim if Qst%dDone else @Hud'%i, Shadow='0',
          ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
    w('NtfBanner', Widget='Rect', Anchor='Top', Pivot='Top', X='0', Y='110', Depth='24', Size='420x62',
      Fill='0,0,0,150', ShowWhen='NtfBOn & Opt.NtfBanner', FadeIn='0.25', FadeOut='0.7', Enabled='1', Immersive='1')
    w('NtfBannerTitle', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='8', Depth='26', Text='{NtfBTitle}',
      Font='7', Size='20', Align='Center', Color='@Alt if NtfBKind == 2 else @Hud', Shadow='0', Enabled='1', Immersive='0')
    w('NtfBannerName', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='36', Depth='26', Text='{NtfBName}',
      Font='7', Size='13', Align='Center', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
    sys.stdout.write('\n'.join(o))
if __name__ == '__main__':
    (eft if sys.argv[1:] == ['eft'] else vanilla)()
