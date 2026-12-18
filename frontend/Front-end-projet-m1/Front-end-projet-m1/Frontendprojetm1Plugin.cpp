#include "Frontendprojetm1.h"
#include "Frontendprojetm1Plugin.h"

#include <QtCore/QtPlugin>

Frontendprojetm1Plugin::Frontendprojetm1Plugin(QObject *parent)
    : QObject(parent)
{
    initialized = false;
}

void Frontendprojetm1Plugin::initialize(QDesignerFormEditorInterface * /*core*/)
{
    if (initialized)
        return;

    initialized = true;
}

bool Frontendprojetm1Plugin::isInitialized() const
{
    return initialized;
}

QWidget *Frontendprojetm1Plugin::createWidget(QWidget *parent)
{
    return new Frontendprojetm1(parent);
}

QString Frontendprojetm1Plugin::name() const
{
    return "Frontendprojetm1";
}

QString Frontendprojetm1Plugin::group() const
{
    return "My Plugins";
}

QIcon Frontendprojetm1Plugin::icon() const
{
    return QIcon();
}

QString Frontendprojetm1Plugin::toolTip() const
{
    return QString();
}

QString Frontendprojetm1Plugin::whatsThis() const
{
    return QString();
}

bool Frontendprojetm1Plugin::isContainer() const
{
    return false;
}

QString Frontendprojetm1Plugin::domXml() const
{
    return "<widget class=\"Frontendprojetm1\" name=\"Frontendprojetm1\">\n"
        " <property name=\"geometry\">\n"
        "  <rect>\n"
        "   <x>0</x>\n"
        "   <y>0</y>\n"
        "   <width>100</width>\n"
        "   <height>100</height>\n"
        "  </rect>\n"
        " </property>\n"
        "</widget>\n";
}

QString Frontendprojetm1Plugin::includeFile() const
{
    return "Frontendprojetm1.h";
}
